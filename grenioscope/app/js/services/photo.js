// Préparation des photos : redressées, réduites, et recadrées depuis l'original quand on zoome sur un objet.

const PIXELS_MAX = 1_100_000; // au-delà, la photo serait réduite de toute façon avant l'analyse
const MARGE = 0.12;

async function decoder(fichier) {
  const url = URL.createObjectURL(fichier);
  try {
    const image = new Image();
    image.src = url;
    await image.decode();
    if (!image.naturalWidth) throw new Error("image vide");
    return image;
  } catch {
    throw { code: "image_rejected", message: "photo illisible" };
  } finally {
    URL.revokeObjectURL(url);
  }
}

function versJpeg(image, zone, largeur, hauteur, qualite) {
  const toile = document.createElement("canvas");
  toile.width = largeur;
  toile.height = hauteur;
  const c = toile.getContext("2d");
  c.imageSmoothingQuality = "high";
  c.fillStyle = "#fff"; // les images transparentes seraient noires en JPEG
  c.fillRect(0, 0, largeur, hauteur);
  c.drawImage(image, zone.x, zone.y, zone.l, zone.h, 0, 0, largeur, hauteur);
  return new Promise((ok, ko) => toile.toBlob((b) => (b ? ok(b) : ko({ code: "image_rejected", message: "conversion impossible" })), "image/jpeg", qualite));
}

/** Zone de l'original correspondant à un cadre { x, y, l, h } exprimé en parts de l'image. */
export function zoneDuCadre(cadre, largeur, hauteur) {
  if (!cadre) return { x: 0, y: 0, l: largeur, h: hauteur };
  const marge = MARGE * Math.max(cadre.l * largeur, cadre.h * hauteur);
  const x = Math.max(0, cadre.x * largeur - marge);
  const y = Math.max(0, cadre.y * hauteur - marge);
  return {
    x, y,
    l: Math.min(largeur, (cadre.x + cadre.l) * largeur + marge) - x,
    h: Math.min(hauteur, (cadre.y + cadre.h) * hauteur + marge) - y,
  };
}

async function reduire(fichier, { cadre, pixels = PIXELS_MAX, qualite = 0.86 } = {}) {
  const image = await decoder(fichier);
  const zone = zoneDuCadre(cadre, image.naturalWidth, image.naturalHeight);
  const k = Math.min(1, Math.sqrt(pixels / (zone.l * zone.h)));
  const largeur = Math.max(1, Math.round(zone.l * k));
  const hauteur = Math.max(1, Math.round(zone.h * k));
  return { blob: await versJpeg(image, zone, largeur, hauteur, qualite), largeur, hauteur };
}

/** Photo prête à être envoyée et affichée. L'original est gardé pour pouvoir zoomer dedans. */
export async function preparerPhoto(fichier, cadre) {
  const { blob, largeur, hauteur } = await reduire(fichier, { cadre });
  return { original: fichier, blob, largeur, hauteur, url: URL.createObjectURL(blob) };
}

export async function vignette(blob) {
  return (await reduire(blob, { pixels: 200_000, qualite: 0.8 })).blob;
}

/** Toute petite image, assez légère pour la liste « vus récemment ». */
export async function miniature(blob) {
  const { blob: b } = await reduire(blob, { pixels: 9_000, qualite: 0.7 });
  return new Promise((ok) => {
    const lecteur = new FileReader();
    lecteur.onload = () => ok(lecteur.result);
    lecteur.onerror = () => ok(null);
    lecteur.readAsDataURL(b);
  });
}
