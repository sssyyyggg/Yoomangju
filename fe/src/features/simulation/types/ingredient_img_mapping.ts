import alcoholImage from "@/assets/images/simulation/alcohol.webp";
import animalsImage from "@/assets/images/simulation/animals.webp";
import beansImage from "@/assets/images/simulation/beans.webp";
import etcImage from "@/assets/images/simulation/etc.webp";
import fermentedImage from "@/assets/images/simulation/fermented.webp";
import flowersImage from "@/assets/images/simulation/flowers.webp";
import fruitsImage from "@/assets/images/simulation/fruits.webp";
import grainImage from "@/assets/images/simulation/grain.webp";
import liquidImage from "@/assets/images/simulation/liquid.webp";
import medicinalImage from "@/assets/images/simulation/medicinal.webp";
import mineralImage from "@/assets/images/simulation/mineral.webp";
import plantsImage from "@/assets/images/simulation/plants.webp";
import processedFruitImage from "@/assets/images/simulation/processedFruit.webp";
import processedGrainImage from "@/assets/images/simulation/processedGrain.webp";
import seedsImage from "@/assets/images/simulation/seeds.webp";
import spicesImage from "@/assets/images/simulation/spices.webp";
import subFermentedImage from "@/assets/images/simulation/subFermented.webp";
import sweetenerImage from "@/assets/images/simulation/sweetener.webp";
import type { SimulationIngredientImageKey } from "./mapping_type";

const INGREDIENT_IMAGE_SRC_MAP: Record<SimulationIngredientImageKey, string> = {
  seeds: seedsImage,
  processedFruit: processedFruitImage,
  plants: plantsImage,
  mineral: mineralImage,
  medicinal: medicinalImage,
  fruits: fruitsImage,
  flowers: flowersImage,
  subFermented: subFermentedImage,
  etc: etcImage,
  beans: beansImage,
  animals: animalsImage,
  alcohol: alcoholImage,
  spices: spicesImage,
  sweetener: sweetenerImage,
  grain: grainImage,
  processedGrain: processedGrainImage,
  liquid: liquidImage,
  fermented: fermentedImage,
};

export const getIngredientImageSrc = (imageKey: SimulationIngredientImageKey) =>
  INGREDIENT_IMAGE_SRC_MAP[imageKey];
