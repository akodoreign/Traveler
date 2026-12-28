#pragma once
// GPU conversion on the same D3D12 list as the AMD provider.
// All inputs and outputs retain the original row order.
constexpr char conversionShader[]=R"(
cbuffer Params : register(b0) {
    row_major float4x4 currentToPrevious;
    float zn, zf, cut, unused;
    uint width, height, outputWidth, outputHeight;
    float2 offset, previousOffset;
};
#ifdef PACK
Texture2D<float4> reconstructed : register(t4);
RWTexture2D<unorm float4> outputImage : register(u5);
[numthreads(8,8,1)]
void main(uint3 tid : SV_DispatchThreadID) {
    uint2 p=tid.xy;
    if(p.x>=outputWidth || p.y>=outputHeight)return;
    float3 value=reconstructed.Load(int3(p,0)).rgb;
    outputImage[p]=float4(pow(saturate(value),1.0/2.2),1);
}
#else
Texture2D<float4> color : register(t0);
Texture2D<uint> depth : register(t1);
Texture2D<float4> oldColor : register(t2);
Texture2D<uint> oldDepth : register(t3);
RWTexture2D<float4> linearImage : register(u0);
RWTexture2D<float> projectedDepth : register(u1);
RWTexture2D<float2> motion : register(u2);
RWTexture2D<unorm float> reactive : register(u3);
RWTexture2D<unorm float> composition : register(u4);
float dist(uint raw){return zn+raw*((zf-zn)/65535.0);}
[numthreads(8,8,1)]
void main(uint3 tid : SV_DispatchThreadID) {
    uint2 p=tid.xy;
    if(p.x>=width || p.y>=height)return;
    int3 pointAt=int3(p,0);
    float3 c=color.Load(pointAt).rgb;
    uint raw=depth.Load(pointAt);
    float z=dist(raw);
    float d=saturate((zf/(zf-zn))*(1-zn/z));
    linearImage[p]=float4(pow(saturate(c),2.2),1);
    projectedDepth[p]=d;
    float2 velocity=float2(0,0);
    float reject=cut>0.5?0:1;
    [branch] if(cut<0.5 && raw!=65535){
        float2 size=float2(width,height);
        // Remove the projection offset from camera vectors. Restore the
        // prior offset only when sampling previous raw color and depth.
        float2 xy=float2(p)+.5-offset;
        float4 clip=float4((xy/size*2-1)*float2(1,-1),2*d-1,1);
        float4 last=mul(clip,currentToPrevious);
        if(last.w>1e-6 && abs(last.z)<=last.w){
            float2 sampleAt=(.5 + float2(.5,-.5)*last.xy/last.w)*size;
            float2 historyAt=sampleAt+previousOffset;
            if(all(historyAt>=0) && all(historyAt<size)){
                int3 index=int3(historyAt,0);
                float previousZ=zn/(1-(.5+.5*last.z/last.w)*(1-zn/zf));
                if(abs(previousZ-dist(oldDepth.Load(index)))<=max(.055,.004*previousZ)){
                    velocity=sampleAt-xy;
                    float3 err=abs(oldColor.Load(index).rgb-c);
                    reject=saturate((max(err.x,max(err.y,err.z))*255-8)*(5.0/255.0));
                }
            }
        }
    }
    motion[p]=velocity;
    reactive[p]=min(reject,217.0/255.0);
    composition[p]=reject;
}
#endif
)";
