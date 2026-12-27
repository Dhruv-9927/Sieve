import { useState } from "react";
import { ArrowUp, ArrowUpRight, MessageSquareText } from "lucide-react";
import { api, pages, Title } from "./main";
export function Sculpture() {
  return (
    <div aria-hidden className="sculpture">
      <div>
        {Array.from({ length: 7 }, (_, i) => (
          <i
            key={i}
            style={{
              transform:
                "translateZ(" +
                (i * 8 - 24) +
                "px) scale(" +
                (0.42 + i * 0.09) +
                ")",
            }}
          />
        ))}
      </div>
    </div>
  );
}
export function Guide({ go }: any) {
  const [thread, set] = useState<any[]>([]),
    [text, type] = useState(""),
    [busy, wait] = useState(false);
  async function send(t: string) {
    if (!t.trim() || busy) return;
    wait(true);
    type("");
    try {
      const reply = await api("chat", { text: t });
      set([{ t, ...reply }, ...thread]);
    } catch {
      set([
        {
          t,
          message: "Unable to reach the workspace. Try again.",
          page: 0,
          engine: "Unavailable",
        },
        ...thread,
      ]);
    } finally {
      wait(false);
    }
  }
  return (
    <>
      <Title
        name="Research assistant"
        desc="Ask about the primary study and the evidence behind it."
      >
        <button onClick={() => set([])} disabled={busy}>
          Clear chat
        </button>
      </Title>
      <div className="split">
        <section>
          <div className="flex justify-between items-center">
            <div>
              <h2>Ask Sieve</h2>
              <p>
                Questions are matched to study topics. Responses use approved
                summaries. Avoid personal details.
              </p>
            </div>
            <Sculpture />
          </div>
          <form
            className="flex gap-2 my-5"
            onSubmit={(e) => {
              e.preventDefault();
              send(text);
            }}
          >
            <input
              aria-label="Question"
              className="formInput"
              placeholder="How many patients qualified?"
              maxLength={350}
              value={text}
              onChange={(e) => type(e.target.value)}
            />
            <button
              aria-label="Send question"
              className="primary"
              disabled={busy}
            >
              <ArrowUp />
            </button>
          </form>
          <div aria-live="polite">
            {busy && <p>Checking the study…</p>}
            {thread.map((item, i) => (
              <div className="py-4 border-t border-slate-100" key={i}>
                <strong className="break-all">{item.t}</strong>
                <p className="my-3">{item.message}</p>
                <button className="link" onClick={() => go(item.page)}>
                  {pages[item.page]}
                  <ArrowUpRight />
                </button>
                <small>{item.engine}</small>
              </div>
            ))}
          </div>
        </section>
        <section>
          <h2>
            Study questions <MessageSquareText />
          </h2>
          {[
            "How many patients qualified?",
            "Why is a count withheld?",
            "How were dates shifted?",
            "What happened to rejected rows?",
            "How did the canary tests perform?",
          ].map((q) => (
            <button
              className="wide"
              key={q}
              disabled={busy}
              onClick={() => send(q)}
            >
              {q}
            </button>
          ))}
          <p className="mt-5">
            Works offline with no model download or API key. The assistant
            cannot retrieve individual records or give medical advice.
          </p>
        </section>
      </div>
    </>
  );
}
