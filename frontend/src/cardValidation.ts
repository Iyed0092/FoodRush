// Vérification de la carte côté navigateur, pour le CONFORT de l'utilisateur :
// le Payment Service refait toujours toutes ces vérifications.

// Les champs tels qu'ils sont saisis. Ils restent dans l'état du formulaire :
// jamais dans le localStorage, ni dans l'URL, ni dans la console.
export interface CardForm {
  holder: string;
  number: string; // "4242 4242 4242 4242"
  expiry: string; // "MM/AA"
  cvv: string;
}

export type CardErrors = Partial<Record<keyof CardForm, string>>;

export const EMPTY_CARD: CardForm = { holder: "", number: "", expiry: "", cvv: "" };

function digitsOf(value: string, maxLength: number): string {
  return value.replace(/\D/g, "").slice(0, maxLength);
}

// "42424242" -> "4242 4242"
export function formatCardNumber(value: string): string {
  return digitsOf(value, 19).replace(/(.{4})(?=.)/g, "$1 ");
}

// "1229" -> "12/29"
export function formatExpiry(value: string): string {
  const digits = digitsOf(value, 4);
  return digits.length > 2 ? `${digits.slice(0, 2)}/${digits.slice(2)}` : digits;
}

export function formatCvv(value: string): string {
  return digitsOf(value, 4);
}

// "12/29" -> { month: 12, year: 2029 }
export function parseExpiry(expiry: string): { month: number; year: number } {
  const [month, year] = expiry.split("/");
  return { month: Number(month), year: 2000 + Number(year) };
}

// Algorithme de Luhn : en partant de la droite, un chiffre sur deux est doublé
// (moins 9 s'il dépasse 9) ; la somme doit être un multiple de 10.
function passesLuhn(digits: string): boolean {
  const sum = [...digits].reverse().reduce((total, digit, position) => {
    const value = position % 2 === 1 ? Number(digit) * 2 : Number(digit);
    return total + (value > 9 ? value - 9 : value);
  }, 0);
  return sum % 10 === 0;
}

export function validateCard(card: CardForm, now = new Date()): CardErrors {
  const errors: CardErrors = {};

  if (!card.holder.trim()) errors.holder = "Indiquez le nom du titulaire.";
  else if (/\d/.test(card.holder)) errors.holder = "Le nom ne doit pas contenir de chiffres.";

  const number = card.number.replace(/ /g, "");
  if (number.length < 13 || !passesLuhn(number)) errors.number = "Le numéro de carte est invalide.";

  const { month, year } = parseExpiry(card.expiry);
  if (!/^\d{2}\/\d{2}$/.test(card.expiry) || month < 1 || month > 12) {
    errors.expiry = "Indiquez la date au format MM/AA.";
  } else if (new Date(year, month) <= now) {
    // new Date(année, mois) = premier jour du mois SUIVANT : la carte est valable tout le mois indiqué.
    errors.expiry = "La carte est expirée.";
  }

  if (!/^\d{3,4}$/.test(card.cvv)) errors.cvv = "3 ou 4 chiffres.";
  return errors;
}
