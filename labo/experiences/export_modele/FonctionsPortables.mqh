// Exponentielle et logarithme portables : seulement + - * / et des puissances de deux exactes, dans un ordre fixe.
// La meme suite d'operations est ecrite en Python dans fonctions_portables.py : resultats egaux au bit pres.
// (methode et constantes de la bibliotheque publique fdlibm ; erreur sous une unite de derniere position)
double PREFIXE_Puissance2(const int k)          // 2^k exact, pour -1022 <= k <= 1023
  {
   double base=(k<0) ? 0.5 : 2.0,res=1.0;
   int n=(k<0) ? -k : k;
   while(n>0)
     {
      if((n&1)!=0) res*=base;
      n>>=1;
      if(n>0) base*=base;
     }
   return(res);
  }
double PREFIXE_Exp(const double x)
  {
   if(x!=x) return(x);
   if(x>709.782712893384) return(DBL_MAX*2.0);
   if(x<-745.1332191019411) return(0.0);
   const double kd=MathFloor(x*1.4426950408889634+0.5);
   const double haut=x-kd*0.6931471803691238;
   const double bas=kd*1.9082149292705877e-10;
   const double r=haut-bas;
   const double t=r*r;
   const double c=r-t*(0.16666666666666602+t*(-0.0027777777777015593+t*(6.613756321437934e-05
                  +t*(-1.6533902205465252e-06+t*4.1381367970572385e-08))));
   const double y=1.0-((bas-(r*c)/(2.0-c))-haut);
   const int k=(int)kd;
   const int k1=k/2;                            // en deux fois : 2^k peut sortir des bornes
   return(y*PREFIXE_Puissance2(k1)*PREFIXE_Puissance2(k-k1));
  }
union PREFIXE_Bits { double d; ulong u; };
double PREFIXE_Log(const double v)
  {
   if(v!=v) return(v);
   PREFIXE_Bits b;
   if(v<=0.0)
     {
      b.u=(v==0.0) ? 0xFFF0000000000000 : 0x7FF8000000000000;   // moins l'infini, ou pas un nombre
      return(b.d);
     }
   if(v>DBL_MAX) return(v);
   b.d=v;
   int k=0;
   if(v<2.2250738585072014e-308) { b.d=v*18014398509481984.0; k=-54; }     // nombres minuscules
   k+=(int)((b.u>>52)&0x7FF)-1022;
   b.u=(b.u&0x000FFFFFFFFFFFFF)|0x3FE0000000000000;             // m entre 0.5 et 1
   double m=b.d;
   if(m<0.7071067811865476) { m=m*2.0; k--; }
   const double f=m-1.0;
   const double s=f/(2.0+f);
   const double z=s*s;
   const double w=z*z;
   const double t1=w*(0.3999999999940942+w*(0.22222198432149784+w*0.15313837699209373));
   const double t2=z*(0.6666666666666735+w*(0.2857142874366239+w*(0.1818357216161805+w*0.14798198605116586)));
   const double r=t2+t1;
   const double h=0.5*f*f;
   const double kd=(double)k;
   return(kd*0.6931471803691238-((h-(s*(h+r)+kd*1.9082149292705877e-10))-f));
  }
