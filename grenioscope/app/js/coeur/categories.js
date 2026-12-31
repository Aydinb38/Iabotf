// Familles d'objets, modes d'envoi et canaux de vente : le vocabulaire commun à la cote, aux consignes et à l'interface.

export const CATEGORIES = {
  vaisselle: "Vaisselle et verres",
  cuisine: "Cuisine",
  deco: "Déco et luminaires",
  mobilier: "Petits meubles",
  jouets: "Jouets",
  enfant: "Enfant et bébé",
  "jeux-video": "Jeux vidéo",
  "cartes-figurines": "Cartes et figurines",
  livres: "Livres, BD et papiers",
  musique: "Musique et films",
  "hifi-photo": "Hi-fi, photo et radio",
  tech: "High-tech",
  vetements: "Vêtements et sacs",
  "bijoux-montres": "Bijoux et montres",
  linge: "Linge et mercerie",
  outils: "Outils et jardin",
  sport: "Sport et loisirs",
  collection: "Collection et publicité",
  art: "Art et antiquités",
  divers: "Divers",
};

// Du plus simple au plus contraignant à expédier.
export const ENVOIS = {
  lettre: "Lettre suivie",
  petit: "Petit colis (moins de 2 kg)",
  colis: "Colis (2 à 10 kg)",
  lourd: "Colis lourd ou fragile",
  surplace: "Remise en main propre",
};

export const ETATS = {
  neuf: "Neuf",
  tres_bon: "Très bon état",
  bon: "Bon état",
  moyen: "État moyen",
  abime: "Abîmé ou en panne",
};

export const DEMANDES = ["forte", "moyenne", "faible"];

// De la plus grave à la moins grave. Seul « interdit » fait refuser l'achat : tous les objets de ce genre sont invendables.
export const ALERTES = {
  interdit: "Vente interdite",
  copie: "Gare aux copies",
  regle: "Vente encadrée",
  securite: "Sécurité",
};
