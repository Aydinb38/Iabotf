//--- Les heures, par la seule arithmetique des entiers. Jumeau de labo/portable/heures.py (memes fonctions, meme ordre).
//--- Tables (NB_FENETRES, FENETRES, SEANCE, ...) : ecrites par labo/portable/generer.py.
const long JOUR=86400;

long jours_civils(long a,const long m,const long j)
  {
   if(m<=2) a=a-1;
   const long ere=a/400;
   const long yoe=a-ere*400;
   const long doy=(153*((m+9)%12)+2)/5+j-1;
   return(ere*146097+yoe*365+yoe/4-yoe/100+doy-719468);
  }
long annee_de(const long jour)
  {
   const long z=jour+719468;
   const long ere=z/146097;
   const long doe=z-ere*146097;
   const long yoe=(doe-doe/1460+doe/36524-doe/146096)/365;
   const long doy=doe-(365*yoe+yoe/4-yoe/100);
   long a=yoe+ere*400;
   if((5*doy+2)/153>=10) a=a+1;
   return(a);
  }
long nieme_dimanche(const long annee,const long mois,const long n)
  {
   const long premier=jours_civils(annee,mois,1);
   return(premier+(7-(premier+4)%7)%7+7*(n-1));
  }
long dernier_dimanche(const long annee,const long mois)     // mois de 31 jours seulement (mars, octobre)
  {
   const long dernier=jours_civils(annee,mois,31);
   return(dernier-(dernier+4)%7);
  }
int ete_us(const long t)
  {
   const long a=annee_de(t/JOUR);
   return((t>=nieme_dimanche(a,3,2)*JOUR+25200 && t<nieme_dimanche(a,11,1)*JOUR+21600) ? 1 : 0);
  }
int ete_ue(const long t)
  {
   const long a=annee_de(t/JOUR);
   return((t>=dernier_dimanche(a,3)*JOUR+3600 && t<dernier_dimanche(a,10)*JOUR+3600) ? 1 : 0);
  }
int ete_sydney(const long t)
  {
   const long a=annee_de(t/JOUR);
   return((t>=nieme_dimanche(a,10,1)*JOUR-28800 || t<nieme_dimanche(a,4,1)*JOUR-28800) ? 1 : 0);
  }
long decalage_ny(const long t) { return((ete_us(t)==1) ? -14400 : -18000); }
long decalage_local(const long fuseau,const long t)         // 0 New York, 1 Paris et Francfort, 2 Sydney, 3 UTC
  {
   if(fuseau==0) return(decalage_ny(t));
   if(fuseau==1) return((ete_ue(t)==1) ? 7200 : 3600);
   if(fuseau==2) return((ete_sydney(t)==1) ? 39600 : 36000);
   return(0);
  }
long journee(const long t) { return((t+decalage_ny(t)+25200)/JOUR); }          // journee de seance : commence a 17:00 a New York
long seconde_journee(const long t) { return((t+decalage_ny(t)+25200)%JOUR); }  // secondes depuis 17:00 a New York
long jour_semaine(const long jour) { return((jour+3)%7); }                     // 0 = lundi ... 6 = dimanche
long debut_seance(const int ind,const long jour)            // debut UTC de la seance principale de la journee ; -1 : inconnue
  {
   const long fuseau=SEANCE[ind][0];
   if(fuseau<0) return(-1);
   const long local=jour*JOUR+SEANCE[ind][1]*60;
   return(local-decalage_local(fuseau,local));
  }
long minute_seance(const int ind,const long t)              // minutes depuis le debut de la seance principale (negatif avant)
  {
   const long d=debut_seance(ind,journee(t));
   if(d<0) return(-100000);
   return((t>=d) ? (t-d)/60 : -((d-t+59)/60));
  }
long phase_seance(const int ind,const long t)               // 0 avant, 1 pendant, 2 apres ; -1 : seance inconnue
  {
   if(SEANCE[ind][0]<0) return(-1);
   const long m=minute_seance(ind,t);
   if(m<0) return(0);
   return((m<SEANCE[ind][2]-SEANCE[ind][1]) ? 1 : 2);
  }
int type_ferie(const long jour)                             // 0 non, 1 ferie americain (arret 13:00), 2 demi-seance (13:15)
  {
   int a=0,b=ArraySize(FERIE_JOUR);
   while(a<b)
     {
      const int m=(a+b)/2;
      if(FERIE_JOUR[m]<jour) a=m+1;
      else                   b=m;
     }
   if(a<ArraySize(FERIE_JOUR) && FERIE_JOUR[a]==jour) return(FERIE_TYPE[a]);
   return(0);
  }
int calendrier_valide(const long t)                         // 0 : l'instant est hors du calendrier embarque
  {
   const long j=journee(t);
   return((j>=CALENDRIER[0] && j<=CALENDRIER[1]) ? 1 : 0);
  }
//--- etat 1 ouvert, 0 ferme, -1 calendrier depasse (le robot ne decide plus rien) ; bornes UTC ou -1
int fenetre(const int ind,const long t,long &debut,long &fin)
  {
   debut=-1;
   fin=-1;
   if(calendrier_valide(t)==0) return(-1);
   const long j=journee(t);
   if(jour_semaine(j)>=5) return(0);
   const long s=seconde_journee(t);
   const int ete=ete_us(t);
   for(int q=0;q<NB_FENETRES[ind][ete];q++)
     {
      const long a=(long)FENETRES[ind][ete][q][0]*60;
      const long b=(long)FENETRES[ind][ete][q][1]*60;
      if(s>=a && s<b)
        {
         debut=t-s+a;
         fin=t-s+b;
         if(INDICE_US[ind]==1)
           {
            const int f=type_ferie(j);
            if(f>0)
              {
               const long arret=j*JOUR-decalage_ny(j*JOUR+43200)+((f==1) ? 46800 : 47700);
               if(arret<fin) fin=arret;
               if(t>=fin) { debut=-1; fin=-1; return(0); }
              }
           }
         return(1);
        }
     }
   return(0);
  }
long utc_du_serveur(const long serveur,const long decalage) { return(serveur-decalage); }   // decalage = serveur - UTC (secondes)
//--- serveur regle sur New York + 7 heures : 7200 en hiver, 10800 en ete ; heure doublee de novembre : la premiere des deux
long decalage_regle(const long serveur) { return((ete_us(serveur-10800)==1) ? 10800 : 7200); }
