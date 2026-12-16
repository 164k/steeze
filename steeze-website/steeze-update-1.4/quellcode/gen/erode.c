#include <stdio.h>
#include <stdlib.h>
#include <math.h>
#define N 2048
static float h[N*N],corr[N*N];
int main(int c,char**v){FILE*f=fopen(v[1],"rb");if(fread(h,4,N*N,f)!=N*N||fread(corr,4,N*N,f)!=N*N)return 1;fclose(f);srand(5);
 for(int it=0;it<1500000;it++){float x=rand()/(float)RAND_MAX*(N-3)+1,y=rand()/(float)RAND_MAX*(N-3)+1,dx=0,dy=0,sp=1,w=1,s=0;
  for(int q=0;q<48;q++){int i=x,j=y;float u=x-i,f=y-j;float*a=h+j*N+i;float g00=a[0],g10=a[1],g01=a[N],g11=a[N+1];float gx=(g10-g00)*(1-f)+(g11-g01)*f,gy=(g01-g00)*(1-u)+(g11-g10)*u;float H0=g00*(1-u)*(1-f)+g10*u*(1-f)+g01*(1-u)*f+g11*u*f;
   dx=dx*.1f-gx*.9f;dy=dy*.1f-gy*.9f;float l=sqrtf(dx*dx+dy*dy);if(l<1e-6)break;dx/=l;dy/=l;float nx=x+dx,ny=y+dy;if(nx<1||ny<1||nx>=N-2||ny>=N-2)break;int i2=nx,j2=ny;float u2=nx-i2,f2=ny-j2;float*b=h+j2*N+i2;float H1=b[0]*(1-u2)*(1-f2)+b[1]*u2*(1-f2)+b[N]*(1-u2)*f2+b[N+1]*u2*f2;float dh=H1-H0;
   float cap=fmaxf(-dh,.05f)*sp*w*.9f;float am;if(s>cap||dh>0){am=dh>0?fminf(dh,s):(s-cap)*.3f;s-=am;}else{am=-fminf((cap-s)*.22f,-dh*.6f);s-=am;}
   am*=1-corr[j*N+i];a[0]+=am*(1-u)*(1-f);a[1]+=am*u*(1-f);a[N]+=am*(1-u)*f;a[N+1]+=am*u*f;sp=sqrtf(fmaxf(.01f,sp*sp-dh*.12f));if(sp>6)sp=6;w*=.97f;x=nx;y=ny;}}
 f=fopen(v[2],"wb");fwrite(h,4,N*N,f);fclose(f);return 0;}
