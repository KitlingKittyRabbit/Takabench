// Closed-contour cubic fitting. The input is an ordered subpixel isocontour,
// not a polygon on the binary pixel lattice. All tolerances are canvas units.
#include <algorithm>
#include <cmath>
#include <vector>
#include <limits>

struct P { double x,y; };
static inline P operator+(P a,P b){return {a.x+b.x,a.y+b.y};}
static inline P operator-(P a,P b){return {a.x-b.x,a.y-b.y};}
static inline P operator*(P a,double t){return {a.x*t,a.y*t};}
static inline double dot(P a,P b){return a.x*b.x+a.y*b.y;}
static inline double n2(P a){return dot(a,a);}
static inline double norm(P a){return std::sqrt(n2(a));}
static inline P unit(P a){double n=norm(a); return n>1e-12 ? a*(1./n):P{0,0};}
static inline double clamp(double a,double b,double c){return std::max(b,std::min(c,a));}
struct Seg {P a,b,p; int line;};
struct Ring {
 std::vector<P> p,vin,vout; std::vector<double> s,turn; std::vector<unsigned char> corner;
 std::vector<int> cuts; std::vector<Seg> seg; int n; double len,err,w,h; P start;
 Ring(const double* xy,int count,double tol,double width,double height,double fair):err(tol),w(width),h(height){
   for(int i=0;i<count;i++){P a{xy[2*i],xy[2*i+1]};if(p.empty()||n2(p.back()-a)>1e-12)p.push_back(a);}
   if(p.size()>1 && n2(p.front()-p.back())<1e-10)p.pop_back(); n=(int)p.size();
   if(n<3)return;
   s.resize(n+1);for(int i=1;i<=n;i++)s[i]=s[i-1]+norm(p[i%n]-p[i-1]);len=s[n];
   if(len<1e-4)return;
   // Fair tiny JPEG kinks along a contour with an arc-length quadratic
   // reconstruction (Savitzky-Golay). It leaves smooth quadratic bends in
   // place, unlike plain Gaussian shrinkage. Never move crop anchors or tips.
   if(fair>0 && len>5 && n>6){
     std::vector<P> q=p; const double k[5]={59,54,39,14,-21};
     double step=std::min(1.25*fair,len*.026);
     for(int i=0;i<n;i++){
       double rim=std::min(std::min(p[i].x,w-p[i].x),std::min(p[i].y,h-p[i].y));
       if(rim<1e-6)continue;
       P f=p[i]*k[0];for(int j=1;j<=4;j++)f=f+(sample(s[i]+j*step)+sample(s[i]-j*step))*k[j];
       P delta=f*(1./231)-p[i];double dd=norm(delta);
       P l=unit(p[i]-sample(s[i]-1.6*step)),r=unit(sample(s[i]+1.6*step)-p[i]);
       double sharp=clamp((1-dot(l,r))/.80,0.,1.);
       double maxshift=.47*std::min(1.1,fair)*(1-.90*sharp)*std::min(1.,rim/.9);
       q[i]=p[i]+delta*std::min(1.,maxshift/(dd+1e-12));
       q[i].x=clamp(q[i].x,0.,w);q[i].y=clamp(q[i].y,0.,h);
     }
     p.swap(q);s[0]=0;for(int i=1;i<=n;i++)s[i]=s[i-1]+norm(p[i%n]-p[i-1]);len=s[n];
   }
   vin.resize(n);vout.resize(n);corner.resize(n,0);turn.resize(n);
   double radius=std::min(1.18,len*.14),rt=std::min(.76,len*.09);
   for(int i=0;i<n;i++){
     P left=sample(s[i]-radius),right=sample(s[i]+radius);
     turn[i]=1-clamp(dot(unit(p[i]-left),unit(right-p[i])),-1.,1.);
     int a=edge(p[(i+n-1)%n],p[i]),b=edge(p[i],p[(i+1)%n]);
     if(a!=b&&(a||b))corner[i]=1;
   }
   for(int i=0;i<n;i++)if(!corner[i] && len>4 && turn[i]>1.18){
     bool maxhere=true;
     for(int dir:{-1,1}){int j=i;double dist=0;do{int k=(j+n+dir)%n;dist+=norm(p[k]-p[j]);j=k;if(dist>1.25||j==i)break;
        if(turn[j]>turn[i]+1e-10 || (std::abs(turn[j]-turn[i])<1e-10 && j<i)){maxhere=false;break;}}while(true);}
     if(maxhere)corner[i]=2;
   }
   for(int i=0;i<n;i++){
     if(corner[i]){
       double r=std::min(.58,len*.06);
       vin[i]=unit(p[i]-sample(s[i]-r)); vout[i]=unit(sample(s[i]+r)-p[i]);
       cuts.push_back(i);
     }else{ P t=unit(sample(s[i]+rt)-sample(s[i]-rt));vin[i]=t;vout[i]=t; }
   }
   if(cuts.empty()){
     // First seam on a point of nonzero curvature; the tangent is continuous.
     int i=std::max_element(turn.begin(),turn.end())-turn.begin(); cuts.push_back(i);
   }
   if(cuts.size()==1){int i=cuts[0];double q=std::fmod(s[i]+len*.5,len);
     int j=std::lower_bound(s.begin(),s.begin()+n,q)-s.begin();if(j>=n)j=0;
     if(j==i)j=(j+n/2)%n;cuts.push_back(j);}
   std::sort(cuts.begin(),cuts.end()); start=p[cuts.front()];
   for(size_t k=0;k<cuts.size();k++){int a=cuts[k],b=(k+1<cuts.size()?cuts[k+1]:n+cuts[0]);fit(a,b,0);}
 }
 int edge(P a,P b)const{
   if(a.x<1e-7&&b.x<1e-7)return 1;if(a.x>w-1e-7&&b.x>w-1e-7)return 2;
   if(a.y<1e-7&&b.y<1e-7)return 3;if(a.y>h-1e-7&&b.y>h-1e-7)return 4;return 0;
 }
 P sample(double d)const{
   d=std::fmod(d,len);if(d<0)d+=len;
   int j=std::upper_bound(s.begin(),s.end(),d)-s.begin()-1;j=std::max(0,std::min(n-1,j));
   double t=(d-s[j])/(s[j+1]-s[j]);return p[j]*(1-t)+p[(j+1)%n]*t;
 }
 inline P pt(int i)const{return p[i<n?i:i-n];}
 inline double pos(int i)const{return i<n?s[i]:s[i-n]+len;}
 void fit(int a,int b,int dep){
   int m=b-a; if(m<1)return;P A=pt(a),B=pt(b);P d=B-A;
   double ds=pos(b)-pos(a),l2=n2(d),ch=std::sqrt(l2);
   if(m==1||ds<.22){seg.push_back({A,B,B,1});return;}
   {
     double bound=std::min(err*.48,.12); bool line=l2>1e-9;
     for(int i=a+1;line&&i<b;i++){P q=pt(i)-A; double t=clamp(dot(q,d)/l2,0.,1.);if(n2(q-d*t)>bound*bound)line=false;}
     if(line){seg.push_back({A,B,B,1});return;}
   }
   P t0=vout[a%n],t1=vin[b%n]; if(n2(t0)<.5)t0=unit(pt(a+1)-A);if(n2(t1)<.5)t1=unit(B-pt(b-1));
   std::vector<double> u(m+1);for(int i=1;i<m;i++)u[i]=(pos(a+i)-pos(a))/ds;u[m]=1;
   int split=m/2;P c1,c2;
   for(int iter=0;iter<3;iter++){
      double X0=0,X1=0,F00=0,F11=0,F01=0;
      for(int j=1;j<m;j++){double v=u[j],o=1-v,b1=3*v*o*o,b2=3*v*v*o,z=v*v*(3-2*v);
        P q=pt(a+j)-(A+d*z);X0+=b1*dot(q,t0);X1-=b2*dot(q,t1);F00+=b1*b1;F11+=b2*b2;F01-=b1*b2*dot(t0,t1);}
      double det=F00*F11-F01*F01;double al=ch/3,be=ch/3;
      if(det>1e-14){al=(X0*F11-X1*F01)/det;be=(F00*X1-F01*X0)/det;
        if(al<.0001*ds||be<.0001*ds||al>1.7*ds||be>1.7*ds){al=be=ch/3;}}
      c1=A+t0*al;c2=B-t1*be;
      // Constrain the hull at the crop boundary, so the layer is portable.
      c1.x=clamp(c1.x,0,w);c1.y=clamp(c1.y,0,h);c2.x=clamp(c2.x,0,w);c2.y=clamp(c2.y,0,h);
      double worst=-1;for(int j=1;j<m;j++){double v=u[j],o=1-v;P q=A*(o*o*o)+c1*(3*v*o*o)+c2*(3*v*v*o)+B*(v*v*v);
        double e=n2(q-pt(a+j));if(e>worst){worst=e;split=j;}}
      if(worst<=err*err||dep>45){seg.push_back({c1,c2,B,0});return;}
      if(iter==2 || worst>(16*err)*(16*err) || m>960)break;
      std::vector<double> vnew=u;
      for(int j=1;j<m;j++){double v=u[j],o=1-v;P q=A*(o*o*o)+c1*(3*v*o*o)+c2*(3*v*v*o)+B*(v*v*v);
        P q1=(c1-A)*(3*o*o)+(c2-c1)*(6*v*o)+(B-c2)*(3*v*v);
        P q2=(c2-c1*2+A)*(6*o)+(B-c2*2+c1)*(6*v);P r=q-pt(a+j);double den=n2(q1)+dot(r,q2);
        if(den>1e-12)vnew[j]=clamp(v-dot(r,q1)/den,(u[j-1]+u[j])*.5,(u[j+1]+u[j])*.5);
      }u.swap(vnew);
   }
   if(m>18 && (split<2||split>m-2)){split=std::max(2,std::min(m-2,split));}
   fit(a,a+split,dep+1);fit(a+split,b,dep+1);
 }
};
// Output rows: kind (0=start, 1=line, 2=cubic), c1x,c1y,c2x,c2y,endx,endy.
extern "C" int fit_ring(const double*xy,int n,double tolerance,double w,double h,double fair,double*out,int cap){
  Ring r(xy,n,tolerance,w,h,fair); if(r.seg.empty())return 0; if(int(r.seg.size())+1>cap)return -int(r.seg.size())-1;
  out[0]=0;out[1]=out[2]=out[3]=out[4]=0;out[5]=r.start.x;out[6]=r.start.y;
  int i=1;for(const Seg&v:r.seg){double*q=out+7*i++;q[0]=v.line?1:2;q[1]=v.a.x;q[2]=v.a.y;q[3]=v.b.x;q[4]=v.b.y;q[5]=v.p.x;q[6]=v.p.y;}
  return i;
}
