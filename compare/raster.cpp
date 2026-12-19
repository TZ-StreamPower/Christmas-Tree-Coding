// Portable C++17 geometric reference. No engine, GPU, browser or external libraries.
#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <fstream>
#include <iostream>
#include <stdexcept>
#include <vector>

namespace {
constexpr int W=720,H=1080;
struct V {
 double x,y,z;
 V operator-(V b) const {return {x-b.x,y-b.y,z-b.z};}
 V operator+(V b) const {return {x+b.x,y+b.y,z+b.z};}
 V operator*(double s) const {return {x*s,y*s,z*s};}
 double dot(V b) const {return x*b.x+y*b.y+z*b.z;}
 V unit() const {return *this*(1/std::sqrt(std::max(1e-12,dot(*this))));}
 V cross(V b) const {return {y*b.z-z*b.y,z*b.x-x*b.z,x*b.y-y*b.x};}
};
const V eye=V{-1,.37,1}.unit(), u=V{1,0,1}.unit(), up=eye.cross(u);
const V sun=V{-.88,.78,.27}.unit();
struct Vertex {V p,n,c;};
Vertex vertex(const float* s){
 V d=V{s[0],s[1],s[2]}-V{10.75,8,-5.75};
 return {{W*.5+54*u.dot(d),H*.5-54*up.dot(d),eye.dot(d)},
         {s[3],s[4],s[5]},{s[6],s[7],s[8]}};
}
using Pixel=std::array<unsigned char,3>;
unsigned char encode(double x){
 return static_cast<unsigned char>(std::lround(255*std::pow(std::clamp(x,0.,1.),1./2.2)));
}
void draw(const std::vector<float>& input,std::vector<Pixel>& rgb,std::vector<double>& depth){
 std::fill(rgb.begin(),rgb.end(),Pixel{242,237,224});
 std::fill(depth.begin(),depth.end(),-20.);
 for(size_t i=0;i<input.size();i+=27){
  auto a=vertex(&input[i]), b=vertex(&input[i+9]), c=vertex(&input[i+18]);
  V e=b.p-a.p, f=c.p-a.p;
  double det=e.x*f.y-e.y*f.x;
  if(std::abs(det)<1e-10)continue;
  int x0=std::max(0,int(std::floor(std::min({a.p.x,b.p.x,c.p.x}))));
  int y0=std::max(0,int(std::floor(std::min({a.p.y,b.p.y,c.p.y}))));
  int x1=std::min(W,int(std::ceil(std::max({a.p.x,b.p.x,c.p.x}))));
  int y1=std::min(H,int(std::ceil(std::max({a.p.y,b.p.y,c.p.y}))));
  for(int y=y0;y<y1;y++)for(int x=x0;x<x1;x++){
   double dx=x+.5-a.p.x,dy=y+.5-a.p.y;
   double t=(dx*f.y-dy*f.x)/det,v=(dy*e.x-dx*e.y)/det,r=1-t-v;
   if(std::min({t,v,r}) < -1e-8)continue;
   double z=a.p.z+e.z*t+f.z*v;
   int k=y*W+x;
   if(z>20||z<=depth[k])continue;
   depth[k]=z;
   V n=(a.n*r+b.n*t+c.n*v).unit();
   if(n.dot(eye)<0)n=n*(-1.);
   V col=(a.c*r+b.c*t+c.c*v)*(.48+.52*std::max(0.,n.dot(sun)));
   rgb[k]={encode(col.x),encode(col.y),encode(col.z)};
  }
 }
}
}
int main(int argc,char** argv) try {
 static_assert(sizeof(float)==4&&sizeof(Pixel)==3);
 if(argc!=3)throw std::runtime_error("usage: raster corner.bin cpu.ppm");
 const uint16_t endian=1;
 if(*reinterpret_cast<const unsigned char*>(&endian)!=1)throw std::runtime_error("requires little-endian");
 std::ifstream f(argv[1],std::ios::binary|std::ios::ate);
 auto length=static_cast<std::streamoff>(f.tellg());
 if(length<=0||length%108||length>32*1024*1024)throw std::runtime_error("invalid triangle stream");
 std::vector<float> input(static_cast<size_t>(length/4));
 if(!f.seekg(0).read(reinterpret_cast<char*>(input.data()),length))throw std::runtime_error("read failed");
 for(float x:input)if(!std::isfinite(x)||std::abs(x)>1000)throw std::runtime_error("invalid geometry");
 std::vector<Pixel> rgb(W*H);
 std::vector<double> depth(W*H);
 using clock=std::chrono::steady_clock;
 std::vector<double> times;
 for(int i=0;i<12;i++){
  auto t=clock::now();
  draw(input,rgb,depth);
  if(i>=2)times.push_back(std::chrono::duration<double,std::milli>(clock::now()-t).count());
 }
 std::sort(times.begin(),times.end());
 std::ofstream out(argv[2],std::ios::binary);
 out<<"P6\n720 1080\n255\n";
 out.write(reinterpret_cast<const char*>(rgb.data()),rgb.size()*3);
 out.close();
 if(!out)throw std::runtime_error("write failed");
 std::cout<<"cpu triangles="<<input.size()/27<<" median_ms="<<(times[4]+times[5])/2<<" p95_ms="<<times[9]<<std::endl;
 return 0;
} catch(const std::exception& e){std::cerr<<e.what()<<std::endl;return 1;}
