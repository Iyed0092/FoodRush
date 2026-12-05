// Image de plat avec repli : si le fichier est introuvable, on affiche
// un placeholder FoodRush au lieu d'une image cassée.

const PLACEHOLDER = "/images/placeholder.svg";

type FoodImageProps = {
  src: string;
  alt: string;
  className?: string;
};

export default function FoodImage({ src, alt, className }: FoodImageProps) {
  return (
    <img
      className={className}
      src={src || PLACEHOLDER}
      alt={alt}
      loading="lazy"
      onError={(event) => {
        if (!event.currentTarget.src.endsWith(PLACEHOLDER)) {
          event.currentTarget.src = PLACEHOLDER;
        }
      }}
    />
  );
}
