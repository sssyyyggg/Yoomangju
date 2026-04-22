export const queryKeys = {
  auth: {
    me: () => ["auth", "me"] as const,
  },

  recipes: {
    all: () => ["recipes"] as const,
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
    all: () => ["ingredients"] as const,
    lists: () => ["ingredients", "list"] as const,
    list: (keyword?: string) => ["ingredients", "list", { keyword }] as const,
  },

  chatbot: {
    all: () => ["chatbot"] as const,
    rooms: () => ["chatbot", "rooms"] as const,
    roomList: (userId?: number) => ["chatbot", "rooms", { userId }] as const,
    // history: (roomId: string, params?: ChatRoomHistoryParams) =>
    //   ["chatbot", "history", roomId, params ?? {}] as const,
    summary: (roomId: string) => ["chatbot", "summary", roomId] as const,
  },

  brewingJournal: {
    all: () => ["brewing-journal"] as const,
    lists: () => ["brewing-journal", "list"] as const,
    // list: (params: BrewingJournalListParams) =>
    //   ["brewing-journal", "list", params] as const,
    // detail: (journalId: number) =>
    //   ["brewing-journal", "detail", journalId] as const,
    // calendar: (year: number, month: number) =>
    //   ["brewing-journal", "calendar", year, month] as const,
  },

  fermentation: {
    all: () => ["fermentation"] as const,
    // simulationPreview: (params: FermentationSimulationParams) =>
    //   ["fermentation", "simulation-preview", params] as const,
    // simulationResult: (simulationId: number) =>
    //   ["fermentation", "simulation-result", simulationId] as const,
    // simulationHistory: (userId?: number) =>
    //   ["fermentation", "simulation-history", { userId }] as const,
  },
} as const;
