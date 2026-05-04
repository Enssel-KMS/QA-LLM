import { create } from "zustand";
import { fetchTestcases } from "./api";



export const useQaStore = create((set, get) => ({
  profile: null, // { id, name }

  requirement: "",

  scenarios: [],
  testcases: [],
  reviewedTestcases: [],
  summary: "",

  status: "idle",
  error: null,

  sessions: [],

  activeSessionId: null,

  // 세션별 GeneratePage 대화 상태 저장 (탭 전환 시 복원용)
  conversationBySession: {},

  // 세션별 문서 목록 (탭 전환 시 깜빡임 방지)
  documentsBySession: {},

  setProfile: (p) => set({ profile: p, activeSessionId: null, sessions: [] }),
  setRequirement: (r) => set({ requirement: r }),
  setScenarios: (s) => set({ scenarios: s }),
  setTestcases: (t) => set({ testcases: t }),
  setReviewedTestcases: (t) => set({ reviewedTestcases: t }),
  setSummary: (s) => set({ summary: s }),
  setStatus: (s) => set({ status: s }),
  setError: (e) => set({ error: e }),

  setSessions: (sessions) => set({ sessions }),

  addSession: (session) =>
    set((state) => ({
      sessions: [session, ...state.sessions],
      activeSessionId: session.session_id,
      reviewedTestcases: [],
    })),

  setActiveSession: (id) => set({ activeSessionId: id, reviewedTestcases: [] }),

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

    renameSession: (sessionId, title) =>
    set((state) => ({
      sessions: state.sessions.map((s) =>
        s.session_id === sessionId ? { ...s, title } : s
      ),
    })),


  setDocumentsForSession: (sessionId, docs) =>
    set((state) => ({
      documentsBySession: {
        ...state.documentsBySession,
        [sessionId]: docs,
      },
    })),

  saveConversation: (sessionId, data) =>
    set((state) => ({
      conversationBySession: {
        ...state.conversationBySession,
        [sessionId]: data,
      },
    })),

  clearConversation: (sessionId) =>
    set((state) => {
      const next = { ...state.conversationBySession };
      delete next[sessionId];
      return { conversationBySession: next };
    }),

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
      reviewedTestcases: [],
      summary: "",
      status: "idle",
      error: null,
    }),
  
  fetchTestcasesBySession: async (sessionId) => {
    const targetSessionId = sessionId || get().activeSessionId;

    if (!targetSessionId) {
      set({ testcases: [], status: "idle" });
      return;
    }

    try {
      set({ testcases: [], status: "loading" });

      const res = await fetchTestcases(targetSessionId, "draft");

      if (get().activeSessionId !== targetSessionId) return;

      set({
        testcases: res.testcases || [],
        status: "idle",
      });
    } catch (e) {
      set({
        error: e.message,
        status: "error",
      });
    }
  },
}));
