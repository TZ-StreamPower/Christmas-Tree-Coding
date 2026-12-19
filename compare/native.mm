// Apple desktop reference. Compile with clang++ -std=c++17 -O3 -fobjc-arc native.mm -framework Foundation -framework Metal -o corner
#import <Foundation/Foundation.h>
#import <Metal/Metal.h>
#include <algorithm>
#include <chrono>
#include <cstdio>
#include <vector>
#include <cstdint>

static const char *source=R"MSL(
#include <metal_stdlib>
using namespace metal;
struct V { packed_float3 p,n,c; };
struct Out { float4 pos [[position]]; float3 n,c; };
vertex Out vs(const device V* verts [[buffer(0)]], uint id [[vertex_id]]) {
 float3 e=normalize(float3(-1.,.37,1.)),u=normalize(float3(1.,0.,1.));
 float3 d=float3(verts[id].p)-float3(10.75,8.,-5.75);
 Out o;
 o.pos=float4(.15*dot(u,d),.1*dot(cross(e,u),d),.5-dot(e,d)/40.,1.);
 o.n=float3(verts[id].n); o.c=float3(verts[id].c);
 return o;
}
fragment float4 fs(Out in [[stage_in]]) {
 float3 n=in.n*rsqrt(max(dot(in.n,in.n),1e-12f));
 if(dot(n,float3(-1.,.37,1.))<0.)n=-n;
 float k=.48+.52*max(0.f,dot(n,normalize(float3(-.88,.78,.27))));
 return float4(pow(in.c*k,float3(1./2.2)),1.);
}
)MSL";

int main(int argc,char** argv) {
 @autoreleasepool {
  id<MTLDevice> dev=MTLCreateSystemDefaultDevice();
  if(!dev){NSLog(@"No Metal device");return 1;}
  NSString *path=argc>1?[NSString stringWithUTF8String:argv[1]]:@"corner.bin";
  NSData *data=[NSData dataWithContentsOfFile:path];
  if(!data.length||data.length%108||data.length>dev.maxBufferLength){NSLog(@"Bad input %@",path);return 2;}
  auto buffer=[dev newBufferWithBytes:data.bytes length:data.length options:MTLResourceStorageModeShared];
  auto queue=[dev newCommandQueue];
  NSError *error=nil;
  auto lib=[dev newLibraryWithSource:[NSString stringWithUTF8String:source] options:nil error:&error];
  if(!lib){NSLog(@"%@",error);return 3;}
  auto pd=[MTLRenderPipelineDescriptor new];
  pd.vertexFunction=[lib newFunctionWithName:@"vs"];
  pd.fragmentFunction=[lib newFunctionWithName:@"fs"];
  pd.colorAttachments[0].pixelFormat=MTLPixelFormatRGBA8Unorm;
  pd.depthAttachmentPixelFormat=MTLPixelFormatDepth32Float;
  auto pipeline=[dev newRenderPipelineStateWithDescriptor:pd error:&error];
  if(!pipeline){NSLog(@"%@",error);return 4;}
  auto ds=[MTLDepthStencilDescriptor new];
  ds.depthCompareFunction=MTLCompareFunctionLess;ds.depthWriteEnabled=YES;
  auto depthState=[dev newDepthStencilStateWithDescriptor:ds];
  constexpr NSUInteger w=720,h=1080;
  auto td=[MTLTextureDescriptor texture2DDescriptorWithPixelFormat:MTLPixelFormatRGBA8Unorm width:w height:h mipmapped:NO];
  td.usage=MTLTextureUsageRenderTarget;td.storageMode=MTLStorageModePrivate;
  auto color=[dev newTextureWithDescriptor:td];
  td.pixelFormat=MTLPixelFormatDepth32Float;
  auto depth=[dev newTextureWithDescriptor:td];
  if(!queue||!buffer||!color||!depth||!depthState)return 5;
  auto pass=[MTLRenderPassDescriptor renderPassDescriptor];
  auto ca=pass.colorAttachments[0];
  ca.texture=color;ca.loadAction=MTLLoadActionClear;ca.storeAction=MTLStoreActionStore;
  ca.clearColor=MTLClearColorMake(242./255,237./255,224./255,1);
  pass.depthAttachment.texture=depth;pass.depthAttachment.loadAction=MTLLoadActionClear;
  pass.depthAttachment.clearDepth=1.;pass.depthAttachment.storeAction=MTLStoreActionDontCare;
  using Clock=std::chrono::steady_clock;
  std::vector<double> samples;
  for(int i=0;i<330;i++) @autoreleasepool {
   auto t=Clock::now();
   auto cb=[queue commandBuffer];
   auto enc=[cb renderCommandEncoderWithDescriptor:pass];
   if(!enc)return 6;
   [enc setRenderPipelineState:pipeline];[enc setDepthStencilState:depthState];
   [enc setCullMode:MTLCullModeNone];[enc setVertexBuffer:buffer offset:0 atIndex:0];
   [enc drawPrimitives:MTLPrimitiveTypeTriangle vertexStart:0 vertexCount:data.length/36];
   [enc endEncoding];[cb commit];[cb waitUntilCompleted];
   if(cb.status!=MTLCommandBufferStatusCompleted){NSLog(@"%@",cb.error);return 7;}
   if(i>=30)samples.push_back(std::chrono::duration<double,std::milli>(Clock::now()-t).count());
  }
  std::sort(samples.begin(),samples.end());
  NSLog(@"%@ triangles=%lu median_ms=%.4f p95_ms=%.4f",dev.name,(unsigned long)data.length/108,(samples[149]+samples[150])/2,samples[284]);
  // Single readback after timing. PPM file uses top-left origin.
  constexpr NSUInteger row=((w*4+255)/256)*256;
  auto readback=[dev newBufferWithLength:row*h options:MTLResourceStorageModeShared];
  if(!readback)return 8;
  auto cb=[queue commandBuffer];auto blit=[cb blitCommandEncoder];
  if(!blit)return 9;
  [blit copyFromTexture:color sourceSlice:0 sourceLevel:0 sourceOrigin:MTLOriginMake(0,0,0) sourceSize:MTLSizeMake(w,h,1) toBuffer:readback destinationOffset:0 destinationBytesPerRow:row destinationBytesPerImage:row*h];
  [blit endEncoding];[cb commit];[cb waitUntilCompleted];
  if(cb.status!=MTLCommandBufferStatusCompleted)return 10;
  FILE *out=std::fopen("metal.ppm","wb");
  if(!out)return 11;
  std::fprintf(out,"P6\n720 1080\n255\n");
  auto bytes=static_cast<const uint8_t*>(readback.contents);
  for(NSUInteger y=0;y<h;y++)for(NSUInteger x=0;x<w;x++)
   if(std::fwrite(bytes+y*row+x*4,1,3,out)!=3)return 12;
  return std::fclose(out)==0?0:13;
 }
}
