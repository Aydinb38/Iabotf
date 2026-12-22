//--- Bougies d'une minute, tick par tick. Jumeau de labo/portable/bougies.py (regles et sens des colonnes : voir son en-tete).
const double SEUIL_PIC=0.003;
const long   PIC_MAX_MS=120000;
const long   JAMAIS=1099511627776;       // 2 puissance 40

struct Bougie
  {
   long              t,n,hau,bai,tj;
   double            o,h,l,c,sm,sx,sd,cp;
  };
struct Constructeur
  {
   double            echelle,double_echelle;
   bool              a_brut,bgarde;                 // dernier tick recu
   long              bt;
   double            bb,ba;
   bool              a_attente;                     // tick qui attend le suivant
   long              at;
   double            ab,aa;
   bool              a_prec;                        // dernier tick garde
   long              pt;
   double            pm;
   long              minute,seconde,derniere_minute;
   long              so,sh,sl,sc,bh,ah,bl,al;
   long              n,hau,bai,som,smax,sder;
   bool              doute;                         // dernier tick de la bougie : suspect ? cloture sans lui, minute qui le juge
   long              avant,juge;
   long              doublons,spreads_invalides,pics,desordre,decisions_retardees;

   void              Vider(const double ech)
     {
      echelle=ech; double_echelle=2.0*ech;
      a_brut=false; bgarde=false; a_attente=false; a_prec=false;
      bt=0; at=0; pt=0; bb=0.0; ba=0.0; ab=0.0; aa=0.0; pm=0.0;
      minute=-1; seconde=-1; derniere_minute=-1;
      so=0; sh=0; sl=0; sc=0; bh=0; ah=0; bl=0; al=0;
      n=0; hau=0; bai=0; som=0; smax=0; sder=0;
      doute=false; avant=0; juge=0;
      doublons=0; spreads_invalides=0; pics=0; desordre=0; decisions_retardees=0;
     }
   bool              Suspect() const                // le tick en attente s'ecarte-t-il trop du dernier tick garde ?
     {
      return(a_prec && at-pt<PIC_MAX_MS && MathAbs(0.5*(ab+aa)-pm)/pm>SEUIL_PIC);
     }
   void              Juger(const long minute_du_juge)
     {
      juge=minute_du_juge;
      doute=(juge!=at/60000*60 && Suspect());
      avant=(minute>=0) ? sc : -1;
     }
   void              Entrer()                       // le tick en attente entre dans sa bougie
     {
      const long b=(long)MathFloor(ab*echelle+0.5);
      const long a=(long)MathFloor(aa*echelle+0.5);
      const long s=at/1000;
      if(minute<0)
        {
         minute=s/60;
         so=a+b; sh=a+b; sl=a+b;
         n=0; hau=0; bai=0; som=0; smax=0;
         seconde=-1;
        }
      if(s!=seconde)
        {
         if(seconde>=0)
           {
            sh=(bh+ah>sh) ? bh+ah : sh;
            sl=(bl+al<sl) ? bl+al : sl;
           }
         seconde=s;
         bh=b; bl=b;
         ah=a; al=a;
        }
      else
        {
         bh=(b>bh) ? b : bh;
         ah=(a>ah) ? a : ah;
         bl=(b<bl) ? b : bl;
         al=(a<al) ? a : al;
        }
      if(n>0)
        {
         if(a+b>sc)      hau++;
         else if(a+b<sc) bai++;
        }
      sc=a+b;
      n++;
      sder=a-b;
      som+=sder;
      smax=(sder>smax) ? sder : smax;
     }
   void              Finir(Bougie &f)
     {
      sh=(bh+ah>sh) ? bh+ah : sh;
      sl=(bl+al<sl) ? bl+al : sl;
      f.t=minute*60; f.n=n; f.hau=hau; f.bai=bai;
      f.o=(double)so/double_echelle; f.h=(double)sh/double_echelle; f.l=(double)sl/double_echelle; f.c=(double)sc/double_echelle;
      f.sm=(double)som/((double)n*echelle); f.sx=(double)smax/echelle; f.sd=(double)sder/echelle;
      f.tj=doute ? juge : minute*60;
      f.cp=!doute ? (double)sc/double_echelle : ((avant>=0) ? (double)avant/double_echelle : Manquant());
      minute=-1;
     }
   //--- un tick (heure UTC en millisecondes). finie : la bougie f vient de finir. Rend vrai a l'instant de decision : la
   //--- nouvelle bougie commence a `debut` (s) et s'ouvre au prix `ouverture`. C'est le premier tick valable de la minute, ou le suivant
   //--- si ce premier tick est suspect (il s'ecarte de plus de 0,3 % : peut-etre un pic, le tick suivant le dira).
   bool              Tick(const long t,const double bid,const double ask,bool &finie,Bougie &f,long &debut,double &ouverture)
     {
      finie=false;
      if(a_brut && t<bt) { desordre++; return(false); }
      bool garde=(ask>bid && bid>0.0);
      if(!garde) spreads_invalides++;
      if(a_brut && t==bt && bid==bb && ask==ba && bgarde)
        {
         if(garde) doublons++;
         garde=false;
        }
      a_brut=true; bt=t; bb=bid; ba=ask; bgarde=garde;
      if(!garde) return(false);
      if(a_attente)
        {
         Juger(t/60000*60);
         bool pic=false;
         const double m1=0.5*(ab+aa);
         if(a_prec)
           {
            const double m2=0.5*(bid+ask);
            const double d1=MathAbs(m1-pm)/pm;
            const double d2=MathAbs(m1-m2)/m2;
            const double d02=MathAbs(m2-pm)/pm;
            pic=(d1>SEUIL_PIC && d2>SEUIL_PIC && d02<0.25*((d1<d2) ? d1 : d2) && t-pt<PIC_MAX_MS);
           }
         if(pic) pics++;
         else
           {
            a_prec=true; pt=at; pm=m1;
            Entrer();
           }
        }
      a_attente=true; at=t; ab=bid; aa=ask;
      const long nouvelle=t/60000;
      if(minute>=0 && nouvelle!=minute) { Finir(f); finie=true; }
      if(nouvelle==derniere_minute) return(false);
      debut=nouvelle*60;
      if(minute>=0)                                 // le premier tick de la minute etait suspect ; il vient d'etre garde
        {
         derniere_minute=nouvelle;
         decisions_retardees++;
         ouverture=(double)so/double_echelle;
         return(true);
        }
      if(a_prec && t-pt<PIC_MAX_MS && MathAbs(0.5*(bid+ask)-pm)/pm>SEUIL_PIC) return(false);
      derniere_minute=nouvelle;
      ouverture=(double)((long)MathFloor(bid*echelle+0.5)+(long)MathFloor(ask*echelle+0.5))/double_echelle;
      return(true);
     }
   //--- la bougie en cours telle qu'elle est, sans rien changer a l'etat. Pour le SECOND indice : a l'instant de decision du premier (minute
   //--- `debut`), sa derniere bougie a commence avant `debut` et ne recevra plus de tick, mais aucun tick ne l'a encore fermee.
   //--- Son dernier tick ne compte pas s'il est suspect : seul le tick suivant, pas encore recu, dira si c'est un pic. Faux : pas de bougie en
   //--- cours (sans ce tick) ; la derniere bougie connue est alors la derniere bougie finie.
   bool              Apercu(Bougie &f)
     {
      Constructeur copie=this;
      if(copie.a_attente && !copie.Suspect()) copie.Entrer();
      copie.a_attente=false;
      if(copie.minute<0) return(false);
      copie.doute=false;
      copie.Finir(f);
      return(true);
     }
   //--- fin des ticks : dans les essais seulement, jamais dans le robot
   bool              Fermer(Bougie &f)
     {
      if(a_attente) { Juger(JAMAIS); Entrer(); a_attente=false; }
      if(minute<0) return(false);
      Finir(f);
      return(true);
     }
  };
