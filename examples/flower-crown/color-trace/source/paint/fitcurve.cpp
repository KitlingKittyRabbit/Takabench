// Fit closed, subpixel iso-contours with piecewise cubic Beziers.
// The internal tracing helper is not needed to view the SVG.
#include <algorithm>
#include <cmath>
#include <cstdio>
#include <numeric>
#include <string>
#include <vector>
struct P { double x,y; P operator+(P b)const{return{x+b.x,y+b.y};} P operator-(P b)const{return{x-b.x,y-b.y};} P operator*(double k)const{return{x*k,y*k};} };
double dot(P a,P b){return a.x*b.x+a.y*b.y;} double norm(P a){return std::hypot(a.x,a.y);} P unit(P a){double n=norm(a);return n>1e-10?a*(1/n):P{0,0};}
std::string n(double v){char b[32]; v=std::round(v*10.)/10.; if(std::abs(v)<.05)v=0.; std::snprintf(b,32,"%.1f",v);std::string s(b);if(s.size()>2 && s.substr(s.size()-2)==".0")s.resize(s.size()-2);if(s.size()>1&&s[0]=='0'&&s[1]=='.')s.erase(0,1);else if(s.size()>2&&s[0]=='-'&&s[1]=='0'&&s[2]=='.')s.erase(1,1);return s;}
std::string xy(P a){return n(a.x)+" "+n(a.y);} double distline(P p,P a,P b){P ab=b-a;double d=dot(ab,ab);if(d<1e-9)return norm(p-a);double t=std::clamp(dot(p-a,ab)/d,0.,1.);return norm(p-a-ab*t);}
struct Fitter {
 std::vector<P> p; std::vector<double> s; double eps;std::string out;
 P tangent(int i,int lo,int hi){int a=i,b=i;while(a>lo && s[i]-s[a]<2.4)--a;while(b<hi && s[b]-s[i]<2.4)++b;return unit(p[b]-p[a]);}
 void fit(int a,int b,P t0,P t1,int dep){
  double errline=0., chord=norm(p[b]-p[a]), len=s[b]-s[a];for(int i=a+1;i<b;++i)errline=std::max(errline,distline(p[i],p[a],p[b]));
  if(b-a<2 || errline<eps*.72 || dep>40 || len<.6){out+="L"+xy(p[b]);return;}
  double aa=0.,ab=0.,bb=0.,x=0.,y=0.;
  for(int i=a+1;i<b;++i){double u=(s[i]-s[a])/len,v=1-u,b1=3*u*v*v,b2=3*u*u*v;P offset=p[i]-p[a]*(v*v*v+b1)-p[b]*(u*u*u+b2);P va=t0*b1,vb=t1*(-b2);aa+=dot(va,va);ab+=dot(va,vb);bb+=dot(vb,vb);x+=dot(va,offset);y+=dot(vb,offset);}
  double det=aa*bb-ab*ab, l=0.,r=0.;if(det>1e-10){l=(x*bb-y*ab)/det;r=(y*aa-x*ab)/det;}
  if(l<.02*chord || r<.02*chord || l>len*.92 || r>len*.92){l=r=len/3.;}
  P q1=p[a]+t0*l,q2=p[b]-t1*r;double emax=0;int imax=(a+b)/2;
  for(int i=a+1;i<b;++i){double u=(s[i]-s[a])/len,v=1-u;P q=p[a]*(v*v*v)+q1*(3*v*v*u)+q2*(3*v*u*u)+p[b]*(u*u*u);double e=norm(q-p[i]);if(e>emax){emax=e;imax=i;}}
  if(emax<=eps){out+="C"+xy(q1)+" "+xy(q2)+" "+xy(p[b]);return;}
  imax=std::max(a+1,std::min(b-1,imax));P tan=tangent(imax,a,b);fit(a,imax,t0,tan,dep+1);fit(imax,b,tan,t1,dep+1);
 }
 void run(const double* src,int N,double tol,double smooth){eps=tol;std::vector<P> raw;for(int i=0;i<N;i++){P v{src[i*2],src[i*2+1]};if(raw.empty()||norm(v-raw.back())>.0001)raw.push_back(v);}if(raw.size()>1 && norm(raw.front()-raw.back())<.001)raw.pop_back();if(raw.size()<3)return;
  // Equal arclength samples make smoothing and corner tests independent of pixel-grid direction.
  raw.push_back(raw[0]);std::vector<double> d(raw.size(),0.);for(size_t i=1;i<raw.size();i++)d[i]=d[i-1]+norm(raw[i]-raw[i-1]);double len=d.back();int m=std::max(5,(int)std::ceil(len/.72));double h=len/m;std::vector<P> v(m);int j=1;for(int i=0;i<m;++i){double pos=h*i;while(j+1<(int)d.size()&&d[j]<pos)++j;double t=(pos-d[j-1])/(d[j]-d[j-1]);v[i]=raw[j-1]*(1-t)+raw[j]*t;}
  auto wrap=[&](int i){return(i%m+m)%m;};std::vector<P> sm(m);double sg=std::min(smooth,len*.025);int k=std::min(m/3,(int)std::ceil(sg*2.7/h));for(int i=0;i<m;++i){P sum{0,0};double w=0;for(int q=-k;q<=k;q++){double e=sg>.001?std::exp(-.5*std::pow(q*h/sg,2)):(q==0?1:0);sum=sum+v[wrap(i+q)]*e;w+=e;}sm[i]=sum*(1/w);}
  int reach=std::max(1,std::min(m/5,(int)std::round(2.3/h)));std::vector<double> turn(m);for(int i=0;i<m;++i){P l=unit(sm[i]-sm[wrap(i-reach)]),r=unit(sm[wrap(i+reach)]-sm[i]);turn[i]=1-dot(l,r);}std::vector<int> candidates(m);std::iota(candidates.begin(),candidates.end(),0);std::sort(candidates.begin(),candidates.end(),[&](int a,int b){return turn[a]>turn[b];});std::vector<int> corners;std::vector<bool> used(m,false);
  for(int i:candidates){if(turn[i]<.52)break;if(used[i])continue;corners.push_back(i);for(int s=-reach-1;s<=reach+1;s++)used[wrap(i+s)]=true;}
  int start=corners.empty()?candidates.front():corners.front();if(corners.empty()){corners={start,wrap(start+m/2)};}else if(corners.size()==1)corners.push_back(wrap(start+m/2));
  for(int i=0;i<=m;++i)p.push_back(sm[wrap(start+i)]);s.resize(m+1);s[0]=0.;for(int i=1;i<=m;i++)s[i]=s[i-1]+norm(p[i]-p[i-1]);for(int &c:corners)c=wrap(c-start);std::sort(corners.begin(),corners.end());corners.push_back(m);out="M"+xy(p[0]);for(size_t n=1;n<corners.size();n++){int a=corners[n-1],b=corners[n];P t0=tangent(a,a,b),t1=tangent(b,a,b);if(turn[wrap(a+start)]<.52)t0=unit(sm[wrap(a+start+reach)]-sm[wrap(a+start-reach)]);if(turn[wrap(b+start)]<.52)t1=unit(sm[wrap(b+start+reach)]-sm[wrap(b+start-reach)]);fit(a,b,t0,t1,0);}out+="Z";
 }
};
extern "C" const char* trace(const double* p,int n,double tol,double smooth){static thread_local std::string result;Fitter f;f.run(p,n,tol,smooth);result=std::move(f.out);return result.c_str();}
