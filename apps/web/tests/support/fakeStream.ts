import { vi, type Mock } from "vite-plus/test";
import type { ChessValues, Message } from "@langchain-chess/chess-ui";

/** Shared stand-in for `useStream`; each test file installs it with `vi.mock` so it is hoisted. */
export function useStreamMock() {
  return {
    useStream: (options: Record<string, unknown>) => {
      lastOptions.current = options;
      optionsLog.push(options);
      const threadId = options.threadId as string | null;
      return {
        ...fake,
        threadId,
        ...(threadId ? fake.threads[threadId] : undefined),
        // Late-bound so a test can swap `fake.submit` without re-rendering.
        submit: (...args: unknown[]) => fake.submit(...args),
        hydrate: (...args: unknown[]) => fake.hydrate(...args),
      };
    },
  };
}

export interface FakeStreamState {
  values: ChessValues;
  messages: Message[];
  isLoading: boolean;
  isThreadLoading: boolean;
  /** Settles when a thread load is done; 2.x's never rejects, and a failed one sets `error`. */
  hydrationPromise: Promise<void>;
  error: unknown;
}

export interface FakeStream extends FakeStreamState {
  // Tests read submitted inputs loosely; the hook under test is what types them.
  // oxlint-disable-next-line typescript/no-explicit-any
  submit: Mock<(...args: any[]) => Promise<void>>;
  hydrate: Mock<(...args: unknown[]) => Promise<void>>;
  /** Per-thread overrides, so a test can hold two games apart like the real hook does. */
  threads: Record<string, Partial<FakeStreamState>>;
}

export const fake: FakeStream = {
  values: {},
  messages: [],
  isLoading: false,
  isThreadLoading: false,
  hydrationPromise: Promise.resolve(),
  error: undefined,
  submit: vi.fn(() => Promise.resolve()),
  hydrate: vi.fn(() => Promise.resolve()),
  threads: {},
};

export const lastOptions: { current: Record<string, unknown> | null } = { current: null };
export const optionsLog: Record<string, unknown>[] = [];

export function resetFake(values: ChessValues = {}, messages: Message[] = []): void {
  fake.values = values;
  fake.messages = messages;
  fake.isLoading = false;
  fake.isThreadLoading = false;
  fake.hydrationPromise = Promise.resolve();
  fake.error = undefined;
  fake.submit = vi.fn(() => Promise.resolve());
  fake.hydrate = vi.fn(() => Promise.resolve());
  fake.threads = {};
  lastOptions.current = null;
  optionsLog.length = 0;
}
