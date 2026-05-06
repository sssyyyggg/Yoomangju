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
    ALL: ["recipes"] as const,
    LIST: () => [...QUERY_KEYS.RECIPES.ALL, "list"] as const,
    SEARCH: (condition: object, pageable: object) =>
      [...QUERY_KEYS.RECIPES.ALL, "search", { ...condition, ...pageable }] as const,
    DETAIL: (recipeId: number) =>
      [...QUERY_KEYS.RECIPES.ALL, "detail", recipeId] as const,
    LITERATURES: () => [...QUERY_KEYS.RECIPES.ALL, "literatures"] as const,
    CLUSTER: (recipeId: string) => [...QUERY_KEYS.RECIPES.ALL, "cluster", recipeId] as const,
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
    detail: (logId: number) =>
      [...QUERY_KEYS.brewingJournal.ALL(), "detail", logId] as const,
    calendar: (year: number, month: number) =>
      [...QUERY_KEYS.brewingJournal.ALL(), "calendar", year, month] as const,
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
