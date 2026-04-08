import { create } from "zustand";

export const useQaStore = create((set) => ({
  profile: null, // { id, color, name, teamId, teamLabel }

  requirement: "",

  scenarios: [],
  testcases: [],
  summary: "",

  status: "idle", // idle | loading | done | error
  error: null,

  // 세션 히스토리
  sessions: [
    { id: "s1", name: "로그인 플로우", docCount: 2, tcCount: 8, status: "active" },
    { id: "s2", name: "결제 모듈",    docCount: 3, tcCount: 12, status: "done" },
    { id: "s3", name: "API v2 스펙",  docCount: 0, tcCount: 0,  status: "idle" },
    { id: "s4", name: "회원가입 검증", docCount: 0, tcCount: 0,  status: "idle" },
  ],
  activeSessionId: "s1",

  setProfile: (p) => set({ profile: p }),
  setRequirement: (r) => set({ requirement: r }),
  setScenarios: (s) => set({ scenarios: s }),
  setTestcases: (t) => set({ testcases: t }),
  setSummary: (s) => set({ summary: s }),
  setStatus: (s) => set({ status: s }),
  setError: (e) => set({ error: e }),

  addSession: () =>
    set((state) => {
      const active = state.sessions.find((s) => s.id === state.activeSessionId);
      // 현재 활성 세션이 이미 빈 상태면 새로 생성하지 않음
      if (active && active.docCount === 0 && active.tcCount === 0) {
        return state;
      }
      const id = `s-${Date.now()}`;
      return {
        sessions: [
          { id, name: "새 작업", docCount: 0, tcCount: 0, status: "active" },
          ...state.sessions,
        ],
        activeSessionId: id,
      };
    }),

  setActiveSession: (id) => set({ activeSessionId: id }),

  updateActiveSession: (data) =>
    set((state) => ({
      sessions: state.sessions.map((s) =>
        s.id === state.activeSessionId ? { ...s, ...data } : s
      ),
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