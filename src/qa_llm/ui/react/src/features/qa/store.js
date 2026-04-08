import { create } from "zustand";

export const useQaStore = create((set) => ({
  profile: null, // { id, color, name, teamId, teamLabel }

  requirement: "",

  scenarios: [],
  testcases: [],
  summary: "",

  status: "idle", // idle | loading | done | error
  error: null,

  setProfile: (p) => set({ profile: p }),
  setRequirement: (r) => set({ requirement: r }),
  setScenarios: (s) => set({ scenarios: s }),
  setTestcases: (t) => set({ testcases: t }),
  setSummary: (s) => set({ summary: s }),
  setStatus: (s) => set({ status: s }),
  setError: (e) => set({ error: e }),

  setAll: ({ scenarios, testcases, summary }) =>
    set({
      scenarios: scenarios || [],
      testcases: testcases || [],
      summary: summary || "",
    }),

  reset: () =>
    set({
      scenarios: [],
      testcases: [],
      summary: "",
      status: "idle",
      error: null,
    }),
}));