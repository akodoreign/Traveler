"""The Lion's stones. A shared last liberty determines the game at Shiro Akodo."""
from copy import deepcopy
from kudo_staging import code

OPENING=("....B....",
         "....B..BB",
         "BBBBBBBB.",
         "BBBBBW.WW",
         "BWWW.BBBW",
         "BB.BWWWWW",
         "BBWWWWWWW",
         "WW..W....",
         "WW..W....")
MOVES=(33,47,26,40)
SCENE={1:'board',2:'first',3:'answer',4:'noticed',5:'playful',6:'everything',
       7:'wait',8:'thanks',10:'end'}
REPORT=('report','rest','proud')

def cue(label):
    return code('::Rokugan.lionBoard("'+label+'");')
def story(room):
    return room['event']['#25#']['page'][1]['cmdblock'][0]['cmdblocks'][0]
def stage(maps):
    if 'M242' not in maps:return
    cmds=story(maps['M242'])
    if cmds[1]==cue('board'):return
    assert len(cmds)==16 and cmds[0]['lvar']=='G1201'
    assert cmds[3]['text']=='The stones click for a long time. She lets him win, once.'
    assert cmds[7]['text']=='A pause.' and cmds[8]['text']=='Thank you.'
    assert 'P104'in cmds[10]['code'] and cmds[15]['dest']['mapid']=='M281'
    assert cmds[9]['reqs']==[dict(lvar='G569',op='==',rvar=True)]
    extra=cmds[9]['cmdblocks'][0]
    assert len(extra)==3 and extra[1]['text']=='A pause.'
    for j in range(2,-1,-1):extra.insert(j,cue(REPORT[j]))
    for i,label in reversed(list(SCENE.items())):cmds.insert(i,cue(label))

def original(room):
    out=deepcopy(room)
    cmds=story(out)
    for i,label in SCENE.items():
        assert cmds.pop(i)==cue(label)
    extra=cmds[9]['cmdblocks'][0]
    for j,k in enumerate(REPORT):
        assert extra.pop(j)==cue(k)
    return out

def neighbors(i):
    if i%9:yield i-1
    if i%9<8:yield i+1
    if i>=9:yield i-9
    if i<72:yield i+9
def connected(board,i):
    chain={i}
    stack=[i]
    edge=set()
    while stack:
        for j in neighbors(stack.pop()):
            if board[j]!=board[i]:
                edge.add(j)
            elif j not in chain:
                chain.add(j)
                stack.append(j)
    return chain,edge
def play(board,moves,start=1):
    out=board.copy()
    record=[]
    states={tuple(board)}
    who=start
    for i in moves:
        assert out[i]==0
        out[i]=who
        taken=set()
        for j in neighbors(i):
            if out[j]==3-who:
                blocks,edge=connected(out,j)
                if all(out[k]for k in edge):
                    taken.update(blocks)
                    for k in blocks:out[k]=0
        assert any(not out[k]for k in connected(out,i)[1])
        assert tuple(out)not in states
        states.add(tuple(out))
        record.append(sorted(taken))
        who=3-who
    return out,record

def sequence():
    start=''.join(OPENING)
    a,b=([i for i,c in enumerate(start)if c==col]for col in 'BW')
    assert len(a)==len(b)+1
    seq=[n for pair in zip(a,b)for n in pair]+[a[-1]]
    state,captures=play([0]*81,seq)
    assert not any(captures)
    assert state==['.BW'.index(c)for c in start]
    return seq

def score(board):
    # Both armies keep liberties after the exchange. The castle counts
    # stones plus surrounded territory, with 6.5 komi for White.
    result=[0,0,6.5]
    seen=set()
    for i,v in enumerate(board):
        if i in seen:continue
        group,edge=connected(board,i)
        seen.update(group)
        if not v:
            v,={board[j]for j in edge}
        else:
            assert len([j for j in edge if not board[j]])>1
        result[v]+=len(group)
    return tuple(result[1:])
