export type User = { id: number; phone: string; full_name: string; role: string; grade: number | null };

export type Book = {
  id: number;
  subject_id: number;
  title: string;
  author: string | null;
  grade: number | null;
  display_mode: "digital" | "pdf";
  cover_url: string | null;
};

export type ProblemStatus = "not_started" | "in_progress" | "independent" | "with_help" | "shown";

export type ProblemItem = {
  id: number;
  number: string;
  page: number | null;
  kind: "example" | "independent";
  difficulty: number;
  my_status: ProblemStatus;
};

export type Topic = { id: number; order: number; title: string; theory: string | null; problems: ProblemItem[] };

export type BookDetail = Book & { pdf_url: string | null; topics: Topic[]; other_problems: ProblemItem[] };

export type Hint = { level: number; title: string; text: string };

export type Visualization = { template: "parabola"; params: { a: number; b: number; c: number } } | null;

export type SessionState = {
  session_id: number;
  status: "in_progress" | "completed";
  problem: { id: number; number: string; page: number | null; statement: string; kind: string };
  step: {
    id: number;
    index: number;
    total: number;
    prompt: string;
    answer_label: string | null;
    answer_kind: "number" | "expression" | "set" | "choice";
    choices: string[] | null;
    visualization: Visualization;
  } | null;
  hint_level: number;
  max_hint_level: number;
  hints: Hint[];
  can_ask_help: boolean;
  help_wait_seconds: number;
  event: {
    type: "correct" | "wrong" | "invalid" | "help" | "revealed";
    message: string | null;
    explanation: string | null;
    revealed_answer: string | null;
    worked_solution: string | null;
  } | null;
  summary: {
    outcome: "independent" | "with_help" | "shown";
    independent: number;
    with_hint: number;
    revealed: number;
    twin_problem: { id: number; number: string; page: number | null } | null;
    visualization: Visualization;
  } | null;
};

export type Progress = {
  solved: { independent: number; with_help: number; shown: number };
  started_today: number;
  reveals_used_today: number;
  skills: { code: string; name: string; mastery: number; evidence: number }[];
  weak_spots: {
    skill: { code: string; name: string; grade: number | null };
    mastery: number;
    root_causes: { code: string; name: string; grade: number | null; status: "weak" | "untested" }[];
  }[];
};
