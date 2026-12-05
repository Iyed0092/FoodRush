// Informations d'AFFICHAGE des catégories (texte, image, adresse dans l'URL).
// La liste des catégories elle-même vient du Catalog Service (listCategories) ;
// ce fichier dit seulement comment présenter chacune d'elles à l'écran.

import { Category } from "./types/product";

export type CategoryDisplay = {
  category: Category;
  slug: string; // utilisé dans l'URL : /categories/burger
  label: string;
  tagline: string;
  imageUrl: string;
};

export const CATEGORY_DISPLAYS: CategoryDisplay[] = [
  {
    category: Category.BURGER,
    slug: "burger",
    label: "Burgers",
    tagline: "Pains briochés, viandes grillées et recettes veggie.",
    imageUrl: "/images/products/chicken-burger.jpg",
  },
  {
    category: Category.PIZZA,
    slug: "pizza",
    label: "Pizzas",
    tagline: "Pâte fine, sauce tomate maison et fromage fondant.",
    imageUrl: "/images/products/pepperoni.jpg",
  },
  {
    category: Category.WRAP,
    slug: "wrap",
    label: "Wraps",
    tagline: "Généreux, frais et faciles à emporter.",
    imageUrl: "/images/products/chicken-wrap.jpg",
  },
  {
    category: Category.FRENCH_TACOS,
    slug: "french-tacos",
    label: "French Tacos",
    tagline: "Galette grillée à la presse, frites et sauce fromagère maison.",
    imageUrl: "/images/products/tacos-chicken.jpg",
  },
  {
    category: Category.SANDWICH,
    slug: "sandwich",
    label: "Sandwichs",
    tagline: "Club, bánh mì et cheesesteak, garnis à la commande.",
    imageUrl: "/images/products/philly-cheesesteak.jpg",
  },
  {
    category: Category.FRIED_CHICKEN,
    slug: "poulet-frit",
    label: "Poulet frit",
    tagline: "Tenders, wings et buckets croustillants.",
    imageUrl: "/images/products/hot-wings.jpg",
  },
  {
    category: Category.SALAD,
    slug: "salade",
    label: "Salades",
    tagline: "Fraîches, colorées et généreuses.",
    imageUrl: "/images/products/greek-salad.jpg",
  },
  {
    category: Category.BOWL,
    slug: "bowl",
    label: "Bowls",
    tagline: "Poke, burrito et buddha bowls équilibrés.",
    imageUrl: "/images/products/salmon-poke-bowl.jpg",
  },
  {
    category: Category.DESSERT,
    slug: "dessert",
    label: "Desserts",
    tagline: "Brownie, cheesecake et tiramisu faits maison.",
    imageUrl: "/images/products/tiramisu.jpg",
  },
];

export function findDisplayByCategory(category: Category) {
  return CATEGORY_DISPLAYS.find((display) => display.category === category);
}

export function findDisplayBySlug(slug: string | undefined) {
  return CATEGORY_DISPLAYS.find((display) => display.slug === slug);
}
