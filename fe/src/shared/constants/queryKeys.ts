export const QUERY_KEYS = {
  AUTH: {
    ALL: ["auth"] as const,
    USER: () => [...QUERY_KEYS.AUTH.ALL, "user"] as const,
  },
  USER: {
    ALL: ["user"] as const,
    INFO: () => [...QUERY_KEYS.USER.ALL, "info"] as const,
  },
  RECIPES: {
    ALL: () => ["recipes"] as const,
    // lists: () => ["recipes", "list"] as const,
    // list: (params: RecipeListParams) => ["recipes", "list", params] as const,
    // detail: (recipeId: number) => ["recipes", "detail", recipeId] as const,
    // related: (recipeId: number) => ["recipes", "related", recipeId] as const,
    // recommended: (payload: {
    //   ingredientIds?: number[];
    //   season?: string;
    //   preference?: string;
    // }) => ["recipes", "recommended", payload] as const,
  },

  ingredients: {
    ALL: () => ["ingredients"] as const,
    LISTS: () => ["ingredients", "list"] as const,
    LIST: (keyword?: string) => ["ingredients", "list", { keyword }] as const,
  },

  chatbot: {
    ALL: () => ["chatbot"] as const,
    ROOMS: () => ["chatbot", "rooms"] as const,
    ROOM_LIST: (userId?: number) => ["chatbot", "rooms", { userId }] as const,
    // history: (roomId: string, params?: ChatRoomHistoryParams) =>
    //   ["chatbot", "history", roomId, params ?? {}] as const,
    SUMMARY: (roomId: string) => ["chatbot", "summary", roomId] as const,
  },

  brewingJournal: {
    ALL: () => ["brewing-journal"] as const,
    LISTS: () => ["brewing-journal", "list"] as const,
    // list: (params: BrewingJournalListParams) =>
    //   ["brewing-journal", "list", params] as const,
    // detail: (journalId: number) =>
    //   ["brewing-journal", "detail", journalId] as const,
    // calendar: (year: number, month: number) =>
    //   ["brewing-journal", "calendar", year, month] as const,
  },

  FERMERTAION: {
    ALL: () => ["fermentation"] as const,
    // simulationPreview: (params: FermentationSimulationParams) =>
    //   ["fermentation", "simulation-preview", params] as const,
    // simulationResult: (simulationId: number) =>
    //   ["fermentation", "simulation-result", simulationId] as const,
    // simulationHistory: (userId?: number) =>
    //   ["fermentation", "simulation-history", { userId }] as const,
  },
} as const;
