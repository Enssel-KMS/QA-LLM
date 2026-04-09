import { create } from "zustand";

export const useQaStore = create((set) => ({
  profile: null, // { id, name }

  requirement: "",

  scenarios: [],
  testcases: [],
  summary: "",

  status: "idle",
  error: null,

  sessions: [],

  activeSessionId: null,

  setProfile: (p) => set({ profile: p, activeSessionId: null, sessions: [] }),
  setRequirement: (r) => set({ requirement: r }),
  setScenarios: (s) => set({ scenarios: s }),
  setTestcases: (t) => set({ testcases: t }),
  setSummary: (s) => set({ summary: s }),
  setStatus: (s) => set({ status: s }),
  setError: (e) => set({ error: e }),

  setSessions: (sessions) => set({ sessions }),

  addSession: (session) =>
    set((state) => ({
      sessions: [session, ...state.sessions],
      activeSessionId: session.session_id, 
    })),

  setActiveSession: (id) => set({ activeSessionId: id }),

  updateActiveSession: (data) =>
    set((state) => ({
      sessions: state.sessions.map((s) =>
        s.session_id === state.activeSessionId
          ? { ...s, ...data }
          : s
      ),
    })),

    removeSession: (sessionId) =>
    set((state) => ({
      sessions: state.sessions.filter(
        (s) => s.session_id !== sessionId
      ),
      activeSessionId:
        state.activeSessionId === sessionId
          ? null
          : state.activeSessionId,
    })),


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