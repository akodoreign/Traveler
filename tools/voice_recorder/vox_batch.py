"""VoxCPM2, many lines at once (the package reads one at a time). Every row keeps its own place in the model's memory:
prompts are padded on the right (nothing looks ahead, so the padding changes nothing) and overwritten as the row grows."""
import torch
from voxcpm.modules.minicpm4 import model as M
from voxcpm.model.utils import get_dtype

def _step(attn, h, rope, pos, kv, mask):
    b = h.size(0)
    q = attn.q_proj(h).view(b, 1, attn.num_heads, attn.head_dim).transpose(1, 2)
    k = attn.k_proj(h).view(b, 1, attn.num_key_value_heads, attn.head_dim).transpose(1, 2)
    v = attn.v_proj(h).view(b, 1, attn.num_key_value_heads, attn.head_dim).transpose(1, 2)
    if rope is not None:
        q, k = M.apply_rotary_pos_emb(q, k, *rope)
    rows = torch.arange(b, device=h.device)
    kv[0][rows, :, pos] = k[:, :, 0]
    kv[1][rows, :, pos] = v[:, :, 0]
    n = mask.size(-1)
    o = torch.nn.functional.scaled_dot_product_attention(q.contiguous(), kv[0][:, :, :n], kv[1][:, :, :n], attn_mask=mask, enable_gqa=True)
    return attn.o_proj(o.transpose(1, 2).reshape(b, attn.num_heads * attn.head_dim))

def step(lm, h, pos, cache):
    """one more frame for every row; pos: (rows)"""
    rope = lm.rope_emb(pos) if lm.rope_emb is not None else None
    if rope is not None:
        rope = tuple(x[:, None, None, :] for x in rope)
    n = int(pos.max()) + 1
    mask = (torch.arange(n, device=h.device)[None] <= pos[:, None])[:, None, None]
    for i, l in enumerate(lm.layers):
        s = l.scale_depth / l.num_hidden_layers ** .5 if l.use_mup else 1.
        h = h + _step(l.self_attn, l.input_layernorm(h), rope, pos, cache[i], mask) * s
        h = h + l.mlp(l.post_attention_layernorm(h)) * s
    return lm.norm(h)

def prefill(lm, x, room):
    h, kv = lm(inputs_embeds=x, is_causal=True)
    out = []
    for k, v in kv:
        a = k.new_zeros(k.size(0), k.size(1), k.size(2) + room, k.size(3)); b = a.clone()
        a[:, :, :k.size(2)] = k; b[:, :, :v.size(2)] = v
        out.append([a, b])
    return h, out

@torch.inference_mode()
def speak(m, refs, texts, steps=10, cfg=2.0, ratio=6.0):
    """refs: encoded samples (m._encode_wav), texts -> [sound or None (never stopped)]"""
    dev, dt = m.device, get_dtype(m.config.dtype)
    P, D = m.patch_size, m.audio_vae.latent_dim
    tok, feat, tm, am, lim = [], [], [], [], []
    for r, t in zip(refs, texts):
        ids = list(m.text_tokenizer(t))
        a, f, x, y = m._make_ref_prefix(r, torch.device("cpu"))
        n = len(ids) + 1
        tok.append(torch.cat([a.long(), torch.tensor(ids + [m.audio_start_token])])); feat.append(torch.cat([f, torch.zeros(n, P, D)]))
        tm.append(torch.cat([x, torch.ones(n, dtype=x.dtype)])); am.append(torch.cat([y, torch.zeros(n, dtype=y.dtype)]))
        lim.append(int(len(ids) * ratio + 10))
    pad = lambda q: torch.nn.utils.rnn.pad_sequence(q, batch_first=True).to(dev)
    size = torch.tensor([len(t) for t in tok], device=dev); B = len(tok); row = torch.arange(B, device=dev)
    tok, feat, tm, am = pad(tok), pad(feat).to(dt), pad(tm).unsqueeze(-1), pad(am).unsqueeze(-1)
    lim = torch.tensor(lim, device=dev); room = int(lim.max()) + 1
    fe = m.enc_to_lm_proj(getattr(m, "_feat_encoder_raw", m.feat_encoder)(feat))
    x = tm * m.base_lm.embed_tokens(tok) * (m.config.lm_config.scale_emb if m.config.lm_config.use_mup else 1.) + am * fe
    h, c1 = prefill(m.base_lm, x.to(dt), room)
    h = m.fsq_layer(h) * am + h * tm
    r, c2 = prefill(m.residual_lm, m.fusion_concat_proj(torch.cat((h, am * fe), -1)), room)
    h, r = h[row, size - 1], r[row, size - 1]
    cond = feat.new_zeros(B, P, D); pos = size.clone(); who = row.clone(); made = [[] for _ in range(B)]; ok = [False] * B
    for i in range(room):
        p = m.feat_decoder(mu=torch.cat((m.lm_to_dit_proj(h), m.res_to_dit_proj(r)), -1), patch_size=P, cond=cond.transpose(1, 2).contiguous(),
                           n_timesteps=steps, cfg_value=cfg).transpose(1, 2)
        e = m.enc_to_lm_proj(m.feat_encoder(p.unsqueeze(1)))[:, 0]
        end = m.stop_head(m.stop_actn(m.stop_proj(h))).argmax(-1) == 1 if i > 2 else torch.zeros(len(who), dtype=torch.bool, device=dev)
        late = i + 1 >= lim[who]
        flags = torch.stack((end, late)).tolist(); names = who.tolist()
        q = p.float().cpu()
        for j, w in enumerate(names):
            if made[w] is not None and not ok[w]:
                made[w].append(q[j])
                if flags[0][j]: ok[w] = True
                elif flags[1][j]: made[w] = None
        live = [j for j, w in enumerate(names) if not ok[w] and made[w] is not None]
        if not live: break
        if len(live) <= .75 * len(names):                                    # finished rows leave
            k = torch.tensor(live, device=dev); who, pos, h, r, e, p = who[k], pos[k], h[k], r[k], e[k], p[k]
            c1 = [[a[k] for a in l] for l in c1]; c2 = [[a[k] for a in l] for l in c2]
        cond = p
        h = m.fsq_layer(step(m.base_lm, e, pos, c1))
        r = step(m.residual_lm, m.fusion_concat_proj(torch.cat((h, e), -1)), pos, c2)
        pos = pos + 1
    del c1, c2
    out = []
    for w in range(B):
        if not ok[w]: out.append(None); continue
        z = torch.stack(made[w]).reshape(1, -1, D).transpose(1, 2).to(dev).float()
        out.append(m.audio_vae.decode(z).squeeze().float().cpu().numpy())
    return out
