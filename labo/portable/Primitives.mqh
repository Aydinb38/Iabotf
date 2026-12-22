//--- Les primitives. Jumeau de labo/portable/primitives.py : memes fonctions, meme suite d'operations, meme ordre des tests.
//--- Instant de decision, regle des trous et historique demande : voir l'en-tete de primitives.py.
const long   TROU_MAX_S=180;
const long   AGE_MAX=10;            // minutes
const int    TOURS=10;
const double PLAFOND=25.0;
const int    RECUL=6;

struct Serie
  {
   int               ind;
   int               nb;                            // nombre de bougies
   long              t[];
   double            o[],h[],l[],c[];
   long              n[],hau[],bai[];
   double            sm[],sx[],sd[],cp[];
   long              tj[];
   double            r[];                           // colonnes deduites (SerieDeduire)
   long              jour[],mj[],ph[],ms[];
  };

double Manquant() { PortableBits b; b.u=0x7FF8000000000000; return(b.d); }
double ecart_log(const double a,const double b)
  {
   if(!(a>0.0 && b>0.0)) return(Manquant());
   return(log_portable(a/b));
  }
double propre(const double x) { return((x-x==0.0) ? x : Manquant()); }

void SerieTaille(Serie &S,const int n)
  {
   const int res=100000;
   S.nb=n;
   ArrayResize(S.t,n,res); ArrayResize(S.o,n,res); ArrayResize(S.h,n,res); ArrayResize(S.l,n,res); ArrayResize(S.c,n,res);
   ArrayResize(S.n,n,res); ArrayResize(S.hau,n,res); ArrayResize(S.bai,n,res);
   ArrayResize(S.sm,n,res); ArrayResize(S.sx,n,res); ArrayResize(S.sd,n,res);
   ArrayResize(S.cp,n,res); ArrayResize(S.tj,n,res);
   ArrayResize(S.r,n,res); ArrayResize(S.jour,n,res); ArrayResize(S.mj,n,res); ArrayResize(S.ph,n,res); ArrayResize(S.ms,n,res);
  }
void SerieDeduire(Serie &S,const int i)
  {
   S.r[i]=(i>0) ? ecart_log(S.c[i],S.c[i-1]) : Manquant();
   S.jour[i]=journee(S.t[i]);
   S.mj[i]=seconde_journee(S.t[i])/60;
   S.ph[i]=phase_seance(S.ind,S.t[i]);
   S.ms[i]=minute_seance(S.ind,S.t[i]);
  }

//--- recherches
int premier(const long &v[],int a,int b,const long x)
  {
   while(a<b)
     {
      const int m=(a+b)/2;
      if(v[m]<x) a=m+1;
      else       b=m;
     }
   return(a);
  }
int debut_bloc(const Serie &S,const int j,const int genre)
  {
   const int a=premier(S.jour,0,j,S.jour[j]);
   if(a==0) return(-1);
   if(genre==0) return(a);
   if(S.ph[j]!=1) return(-1);
   return(premier(S.ph,a,j,1));
  }
int journees_connues(const Serie &S,const int j,const int maximum)
  {
   int b=debut_bloc(S,j,0);
   if(b<0) return(-1);
   int n=0;
   while(n<maximum)
     {
      b=premier(S.jour,0,b,S.jour[b-1]);
      if(b==0) break;
      n++;
     }
   return(n);
  }
double valeur(const Serie &S,const int i,const int col)
  {
   if(col==0) return(S.c[i]);
   if(col==1) return(S.h[i]-S.l[i]);
   if(col==2) return((double)S.n[i]);
   return(S.sm[i]);
  }

//--- fenetres de prix
double moyenne(const Serie &S,const int j,const int K)
  {
   if(j-K<0) return(Manquant());
   double s=0.0;
   for(int i=j-K;i<j;i++) s+=S.c[i];
   return(propre(s/(double)K));
  }
double ecart_type(const Serie &S,const int j,const int K)
  {
   const double m=moyenne(S,j,K);
   if(m!=m) return(Manquant());
   double s=0.0;
   for(int i=j-K;i<j;i++) s+=(S.c[i]-m)*(S.c[i]-m);
   return(propre(MathSqrt(s/(double)K)));
  }
double score_z(const Serie &S,const int j,const int K)
  {
   const double e=ecart_type(S,j,K);
   if(e!=e) return(Manquant());
   return((e>0.0) ? propre((S.o[j]-moyenne(S,j,K))/e) : 0.0);
  }
double variation(const Serie &S,const int j,const double u,const int k)
  {
   if(j-1-k<0 || !(u>0.0)) return(Manquant());
   const double d=(k>0) ? MathSqrt((double)k) : 1.0;
   return(propre(ecart_log(S.o[j],S.c[j-1-k])/(u*d)));
  }
double plus_haut(const Serie &S,const int j,const int K)
  {
   if(j-K<0) return(Manquant());
   double m=S.h[j-K];
   for(int i=j-K+1;i<j;i++) m=(S.h[i]>m) ? S.h[i] : m;
   return(m);
  }
double plus_bas(const Serie &S,const int j,const int K)
  {
   if(j-K<0) return(Manquant());
   double m=S.l[j-K];
   for(int i=j-K+1;i<j;i++) m=(S.l[i]<m) ? S.l[i] : m;
   return(m);
  }
double place(const Serie &S,const int j,const int K)
  {
   const double a=plus_haut(S,j,K),b=plus_bas(S,j,K);
   if(a!=a) return(Manquant());
   return((a>b) ? propre((S.o[j]-b)/(a-b)) : 0.5);
  }
double largeur(const Serie &S,const int j,const double u,const int K)
  {
   const double a=plus_haut(S,j,K),b=plus_bas(S,j,K);
   if(a!=a || !(u>0.0)) return(Manquant());
   return(propre(ecart_log(a,b)/(u*MathSqrt((double)K))));
  }
double etendue_moyenne(const Serie &S,const int j,const double u,const int K)
  {
   if(j-K<0 || !(u>0.0 && S.o[j]>0.0)) return(Manquant());
   double s=0.0;
   for(int i=j-K;i<j;i++) s+=S.h[i]-S.l[i];
   return(propre(s/(double)K/(u*S.o[j])));
  }
double compression(const Serie &S,const int j,const int K1,const int K2)
  {
   const double a=plus_haut(S,j,K1),b=plus_bas(S,j,K1),c=plus_haut(S,j,K2),d=plus_bas(S,j,K2);
   if(a!=a || c!=c) return(Manquant());
   return((c>d) ? propre((a-b)/(c-d)) : 1.0);
  }
double expo_prix(const Serie &S,const int j,const int w)
  {
   const int n=TOURS*w;
   if(j-n<0) return(Manquant());
   const double k=2.0/((double)w+1.0);
   double e=S.c[j-n];
   for(int i=j-n+1;i<j;i++) e+=k*(S.c[i]-e);
   return(propre(e));
  }
double pente(const Serie &S,const int j,const double u,const int K)
  {
   if(j-K<0 || !(u>0.0 && S.o[j]>0.0)) return(Manquant());
   const double x=(double)K;
   const double m=(x-1.0)/2.0;
   const double c0=S.c[j-K];
   double s=0.0;
   for(int q=0;q<K;q++) s+=((double)q-m)*(S.c[j-K+q]-c0);
   return(propre(s/(x*(x*x-1.0)/12.0)/(u*S.o[j])));
  }
double rang(const Serie &S,const int j,const int col,const int K)
  {
   if(j-1-K<0) return(Manquant());
   const double v=valeur(S,j-1,col);
   double s=0.0;
   for(int i=j-1-K;i<j-1;i++)
     {
      const double x=valeur(S,i,col);
      if(x<v)       s+=1.0;
      else if(x==v) s+=0.5;
     }
   return(s/(double)K);
  }

//--- volatilite
double vol_realisee(const Serie &S,const int j,const int K)
  {
   if(j-K-1<0) return(Manquant());
   return(vol_jusqu_a(S,j,K,S.r[j-1]));
  }
double vol_jusqu_a(const Serie &S,const int j,const int K,const double derniere)
  {
   if(j-K-1<0) return(Manquant());
   double s=0.0;
   int n=0;
   for(int i=j-K;i<j;i++)
     {
      const double r=(i<j-1) ? S.r[i] : derniere;
      if(S.t[i]-S.t[i-1]<=TROU_MAX_S && r==r)
        {
         s+=r*r;
         n++;
        }
     }
   if(n*2<K) return(Manquant());
   return(propre(MathSqrt(s/(double)n)));
  }
double vol_expo(const Serie &S,const int j,const int w)
  {
   const int m=TOURS*w;
   if(j-m-1<0) return(Manquant());
   const double k=2.0/((double)w+1.0);
   double e=0.0;
   int n=0;
   for(int i=j-m;i<j;i++)
      if(S.t[i]-S.t[i-1]<=TROU_MAX_S && S.r[i]==S.r[i])
        {
         double x=S.r[i]*S.r[i];
         if(n==0) e=x;
         else
           {
            if(e>0.0 && x>PLAFOND*e) x=PLAFOND*e;
            e+=k*(x-e);
           }
         n++;
        }
   if(n*2<m) return(Manquant());
   return(propre(MathSqrt(e)));
  }
double rapport_log(const Serie &S,const int j,const double a,const double b) { return(propre(ecart_log(a,b))); }

//--- ancres : journee, seance principale
double ouverture_bloc(const Serie &S,const int j,const int genre)
  {
   const int a=debut_bloc(S,j,genre);
   return((a>=0) ? S.o[a] : Manquant());
  }
double haut_bloc(const Serie &S,const int j,const int genre)
  {
   const int a=debut_bloc(S,j,genre);
   if(a<0) return(Manquant());
   double m=S.o[a];
   for(int i=a;i<j;i++) m=(S.h[i]>m) ? S.h[i] : m;
   return(m);
  }
double bas_bloc(const Serie &S,const int j,const int genre)
  {
   const int a=debut_bloc(S,j,genre);
   if(a<0) return(Manquant());
   double m=S.o[a];
   for(int i=a;i<j;i++) m=(S.l[i]<m) ? S.l[i] : m;
   return(m);
  }
double moyenne_bloc(const Serie &S,const int j,const int genre,const int ponderee)
  {
   const int a=debut_bloc(S,j,genre);
   if(a<0) return(Manquant());
   double s=0.0,p=0.0;
   for(int i=a;i<j;i++)
     {
      const double x=(ponderee==1) ? (double)S.n[i] : 1.0;
      s+=x*S.c[i];
      p+=x;
     }
   return((p>0.0) ? propre(s/p) : S.o[j]);
  }
double unite_bloc(const Serie &S,const int j,const double u,const int genre)
  {
   const int a=debut_bloc(S,j,genre);
   if(a<0) return(Manquant());
   return(propre(u*MathSqrt((double)((j>a) ? j-a : 1))));
  }
double distance(const Serie &S,const int j,const double niveau,const double u)
  {
   if(!(u>0.0)) return(Manquant());
   return(propre(ecart_log(S.o[j],niveau)/u));
  }

//--- niveaux passes
void bornes_passees(const Serie &S,const int j,const int bloc,int &de,int &vers)
  {
   de=-1;
   vers=-1;
   if(bloc==1)
     {
      const int b=debut_bloc(S,j,0);
      if(b<0) return;
      const int a=premier(S.jour,0,b,S.jour[b-1]);
      if(a>0) { de=a; vers=b; }
      return;
     }
   int e=j;
   if(S.ph[j]==1) e=debut_bloc(S,j,1);
   int fin=e;
   for(int tour=0;tour<RECUL+1;tour++)
     {
      if(fin<=0) return;
      const int a=premier(S.jour,0,fin,S.jour[fin-1]);
      if(a==0) return;
      const int x=premier(S.ph,a,fin,1);
      const int y=premier(S.ph,a,fin,2);
      if(y>x)
        {
         de=(bloc==2) ? x : y;
         vers=(bloc==2) ? y : e;
         return;
        }
      fin=a;
     }
  }
double niveau_passe(const Serie &S,const int j,const int bloc,const int quoi)
  {
   int a,b;
   bornes_passees(S,j,bloc,a,b);
   if(a<0 || b<=a) return(Manquant());
   if(quoi==2) return(S.c[b-1]);
   if(quoi==3) return(S.o[a]);
   double m=(quoi==0) ? S.h[a] : S.l[a];
   for(int i=a+1;i<b;i++)
     {
      if(quoi==0) m=(S.h[i]>m) ? S.h[i] : m;
      else        m=(S.l[i]<m) ? S.l[i] : m;
     }
   return(m);
  }
double ecart_ouverture(const Serie &S,const int j,const double u,const int genre)
  {
   const int a=debut_bloc(S,j,genre);
   if(a<0 || !(u>0.0)) return(Manquant());
   const double avant=(genre==0) ? S.c[a-1] : niveau_passe(S,j,2,2);
   return(propre(ecart_log(S.o[a],avant)/u));
  }

//--- comparaison aux journees precedentes
long horloge(const Serie &S,const int i,const int genre) { return((genre==0) ? S.mj[i] : S.ms[i]); }
int derniere_a_l_heure(const Serie &S,const int a,const int b,const int genre,const long minute)
  {
   const int p=((genre==0) ? premier(S.mj,a,b,minute+1) : premier(S.ms,a,b,minute+1))-1;
   if(p<a || minute-horloge(S,p,genre)>AGE_MAX) return(-1);
   return(p);
  }
double bruit(const Serie &S,const int j,const int genre,const int N,const int minimum)
  {
   const int a=debut_bloc(S,j,genre);
   if(a<0 || a==j) return(Manquant());
   const long minute=horloge(S,j,genre)-1;
   double s=0.0;
   int n=0;
   int b=debut_bloc(S,j,0);
   for(int tour=0;tour<N;tour++)
     {
      const int d=premier(S.jour,0,b,S.jour[b-1]);
      if(d==0) return(Manquant());
      const int x=(genre==0) ? d : premier(S.ph,d,b,1);
      if(x<b && (genre==0 || S.ph[x]==1))
        {
         const int p=derniere_a_l_heure(S,x,b,genre,minute);
         if(p>=0)
           {
            const double v=ecart_log(S.c[p],S.o[x]);
            if(v==v)
              {
               s+=(v>=0.0) ? v : -v;
               n++;
              }
           }
        }
      b=d;
     }
   if(n<minimum || !(s>0.0)) return(Manquant());
   return(propre(ecart_log(S.o[j],S.o[a])/(s/(double)n)));
  }
double moyenne_colonne(const Serie &S,const int p,const int col,const int K)
  {
   double s=0.0;
   for(int i=p-K+1;i<=p;i++) s+=valeur(S,i,col);
   return(s/(double)K);
  }
double rapport_habitude(const Serie &S,const int j,const int col,const int K,const int N,const int minimum)
  {
   int b=debut_bloc(S,j,0);
   if(b<0 || j-K<0) return(Manquant());
   const long minute=S.mj[j]-1;
   double s=0.0;
   int n=0;
   for(int tour=0;tour<N;tour++)
     {
      const int d=premier(S.jour,0,b,S.jour[b-1]);
      if(d==0) return(Manquant());
      const int p=derniere_a_l_heure(S,d,b,0,minute);
      if(p>=0)
        {
         if(p-K+1<0) return(Manquant());
         s+=moyenne_colonne(S,p,col,K);
         n++;
        }
      b=d;
     }
   if(n<minimum || !(s>0.0)) return(Manquant());
   return(propre(moyenne_colonne(S,j-1,col,K)/(s/(double)n)));
  }

//--- forme et mouvement
double forme(const Serie &S,const int j,const int K,const int quoi)
  {
   const double a=plus_haut(S,j,K),b=plus_bas(S,j,K);
   if(a!=a) return(Manquant());
   if(!(a>b)) return(0.0);
   const double o=S.o[j-K],c=S.c[j-1];
   if(quoi==0) return(propre((c-o)/(a-b)));
   if(quoi==1) return(propre((a-((o>c) ? o : c))/(a-b)));
   return(propre((((o<c) ? o : c)-b)/(a-b)));
  }
double suite(const Serie &S,const int j,const int K)
  {
   if(j-K<0) return(Manquant());
   int sens=0;
   for(int q=1;q<=K;q++)
     {
      const int d=(S.c[j-q]>S.o[j-q]) ? 1 : ((S.c[j-q]<S.o[j-q]) ? -1 : 0);
      if(q==1) sens=d;
      if(d!=sens || d==0) return((double)(sens*(q-1)));
     }
   return((double)(sens*K));
  }
double part_hausses(const Serie &S,const int j,const int K)
  {
   if(j-K<0) return(Manquant());
   int s=0;
   for(int i=j-K;i<j;i++) if(S.c[i]>S.o[i]) s++;
   return((double)s/(double)K);
  }
double efficacite(const Serie &S,const int j,const int K)
  {
   if(j-1-K<0) return(Manquant());
   double s=0.0;
   for(int i=j-K;i<j;i++) s+=(S.r[i]>=0.0) ? S.r[i] : -S.r[i];
   if(s!=s) return(Manquant());
   const double v=ecart_log(S.c[j-1],S.c[j-1-K]);
   return((s>0.0) ? propre(((v>=0.0) ? v : -v)/s) : 0.0);
  }

double fausse_cassure(const Serie &S,const int j,const double u,const int K1,const int K2,const int cote)
  {
   if(j-K1-K2<0 || !(u>0.0)) return(Manquant());
   if(cote==0)
     {
      const double a=plus_haut(S,j,K1),b=plus_haut(S,j-K1,K2);
      return((a>b && S.o[j]<b) ? propre(ecart_log(a,b)/u) : 0.0);
     }
   const double a=plus_bas(S,j,K1),b=plus_bas(S,j-K1,K2);
   return((a<b && S.o[j]>b) ? propre(ecart_log(b,a)/u) : 0.0);
  }

//--- ticks et cout
double desequilibre(const Serie &S,const int j,const int K)
  {
   if(j-K<0) return(Manquant());
   long a=0,b=0;
   for(int i=j-K;i<j;i++) { a+=S.hau[i]; b+=S.bai[i]; }
   return((a+b>0) ? (double)(a-b)/(double)(a+b) : 0.0);
  }
double cout(const Serie &S,const int j,const double u,const int K)
  {
   if(j-K<0 || !(u>0.0 && S.o[j]>0.0)) return(Manquant());
   return(propre(moyenne_colonne(S,j-1,3,K)/(u*S.o[j])));
  }

//--- saison (petits entiers)
double minute_jour(const Serie &S,const int j) { return((double)S.mj[j]); }
double minute_heure(const Serie &S,const int j) { return((double)(S.t[j]/60%60)); }
double jour_de_semaine(const Serie &S,const int j) { return((double)jour_semaine(S.jour[j])); }
double phase(const Serie &S,const int j) { return((S.ph[j]>=0) ? (double)S.ph[j] : Manquant()); }
double minute_de_seance(const Serie &S,const int j) { return((S.ph[j]==1) ? (double)S.ms[j] : Manquant()); }
double fenetre_courtier(const Serie &S,const int j,const int quoi)
  {
   long d,f;
   if(fenetre(S.ind,S.t[j],d,f)!=1) return(Manquant());
   return((quoi==0) ? (double)((S.t[j]-d)/60) : (double)((f-S.t[j])/60));
  }
double trou(const Serie &S,const int j)
  {
   if(j<1) return(Manquant());
   const long m=(S.t[j]-S.t[j-1])/60-1;
   return((double)((m<1000) ? m : 1000));
  }
double temps_perdu(const Serie &S,const int j,const int K)
  {
   if(j-K<0) return(Manquant());
   const long m=(S.t[j]-S.t[j-K])/60-K;
   return((double)((m<10000) ? m : 10000));
  }

//--- autre indice
int derniere_connue(const Serie &T,const int n,const long limite)
  {
   const int p=premier(T.t,0,n,limite+1)-1;
   if(p<0 || limite-T.t[p]>AGE_MAX*60) return(-1);
   return(p);
  }
int vue(const Serie &T,const long limite,double &prix)
  {
   const int p=premier(T.t,0,T.nb,limite+1)-1;
   prix=Manquant();
   if(p<0) return(-1);
   if(T.tj[p]<=limite) { prix=T.c[p]; return(p); }
   if(T.cp[p]==T.cp[p]) { prix=T.cp[p]; return(p); }
   if(p>0) prix=T.c[p-1];
   return(p-1);
  }
double variation_horloge(const Serie &T,const int p,const double prix,const long limite,const int k,const int K)
  {
   if(p<0) return(Manquant());
   if(limite-T.t[p]>AGE_MAX*60) return(Manquant());
   const int q=derniere_connue(T,p+1,limite-k*60);
   if(q<0) return(Manquant());
   const double v=vol_jusqu_a(T,p+1,K,(p>0) ? ecart_log(prix,T.c[p-1]) : Manquant());
   if(!(v>0.0)) return(Manquant());
   return(propre(ecart_log(prix,(q<p) ? T.c[q] : prix)/(v*MathSqrt((double)k))));
  }
double autre_variation(const Serie &S,const int j,const Serie &T,const int k,const int K)
  {
   const long limite=S.t[j]-60;
   double prix;
   const int p=vue(T,limite,prix);
   return(variation_horloge(T,p,prix,limite,k,K));
  }
double avance_autre(const Serie &S,const int j,const Serie &T,const int k,const int K)
  {
   const long limite=S.t[j]-60;
   double prix;
   const int p=vue(T,limite,prix);
   const double x=variation_horloge(T,p,prix,limite,k,K);
   return(propre(x-variation_horloge(S,j-1,(j>0) ? S.c[j-1] : Manquant(),limite,k,K)));
  }
