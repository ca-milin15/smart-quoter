"use client";

import Link from "next/link";
import { useRef, useState } from "react";
import type { FormEvent } from "react";

type ChatMessage = {
  id: number;
  role: "user" | "assistant";
  content: string;
};

const exampleRequests = [
  "Busco un portátil para diseño gráfico",
  "Necesito un servidor para una pequeña empresa",
  "Recomiéndame un monitor 4K de 27 pulgadas",
];

function SparkleIcon() {
  return (
    <svg aria-hidden="true" viewBox="0 0 24 24" fill="none">
      <path
        d="m12 2 1.8 6.2L20 10l-6.2 1.8L12 18l-1.8-6.2L4 10l6.2-1.8L12 2Z"
        fill="currentColor"
      />
      <path
        d="m19 15 .9 2.1L22 18l-2.1.9L19 21l-.9-2.1L16 18l2.1-.9L19 15Z"
        fill="currentColor"
      />
    </svg>
  );
}

function SendIcon() {
  return (
    <svg aria-hidden="true" viewBox="0 0 24 24" fill="none">
      <path
        d="M12 19V5m0 0L6 11m6-6 6 6"
        stroke="currentColor"
        strokeWidth="1.8"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  );
}

function QuoteIdField({
  value,
  onChange,
}: {
  value: string;
  onChange: (value: string) => void;
}) {
  return (
    <label className="field-label">
      ID cotizacion
      <input
        autoComplete="off"
        className="quote-input"
        onChange={(event) => onChange(event.target.value)}
        placeholder="00000000-0000-0000-0000-000000000000"
        spellCheck={false}
        value={value}
      />
    </label>
  );
}

export default function Home() {
  const [quoteId, setQuoteId] = useState("");
  const [draft, setDraft] = useState("");
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const nextMessageId = useRef(0);

  function submitMessage(text: string) {
    const content = text.trim();
    if (!content) return;

    const userMessageId = ++nextMessageId.current;
    const previewMessageId = ++nextMessageId.current;
    setMessages((current) => [
      ...current,
      { id: userMessageId, role: "user", content },
      {
        id: previewMessageId,
        role: "assistant",
        content:
          "Esta es una vista previa local. Para generar una cotización, conecta la interfaz al flujo de SmartQuoter.",
      },
    ]);
    setDraft("");
  }

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    submitMessage(draft);
  }

  return (
    <main className="app-shell">
      <aside aria-label="Configuración del sistema" className="sidebar">
        <Link aria-label="SmartQuoter, inicio" className="brand" href="/">
          <span aria-hidden="true" className="brand-mark">
            <SparkleIcon />
          </span>
          <span className="brand-name">
            smart<span>quoter</span>
          </span>
        </Link>

        <div className="sidebar-section">
          <p className="sidebar-eyebrow">ESPACIO DE TRABAJO</p>
          <a aria-current="page" className="sidebar-link active" href="#cotizador">
            <span aria-hidden="true" className="sidebar-link-icon">
              <svg viewBox="0 0 24 24" fill="none">
                <path
                  d="M5 5.75A1.75 1.75 0 0 1 6.75 4h10.5A1.75 1.75 0 0 1 19 5.75v12.5A1.75 1.75 0 0 1 17.25 20H6.75A1.75 1.75 0 0 1 5 18.25V5.75Z"
                  stroke="currentColor"
                  strokeWidth="1.6"
                />
                <path
                  d="M8.5 9h7m-7 3.5h7m-7 3.5h4"
                  stroke="currentColor"
                  strokeWidth="1.6"
                  strokeLinecap="round"
                />
              </svg>
            </span>
            Cotizador
          </a>
        </div>

        <section className="config-section">
          <div className="section-heading">
            <span aria-hidden="true" className="settings-icon">
              <svg viewBox="0 0 24 24" fill="none">
                <path
                  d="M12 8.75a3.25 3.25 0 1 0 0 6.5 3.25 3.25 0 0 0 0-6.5Z"
                  stroke="currentColor"
                  strokeWidth="1.6"
                />
                <path
                  d="m19.4 15 .1.1a1.7 1.7 0 0 1-2.4 2.4l-.1-.1a1.7 1.7 0 0 0-2.9 1.2v.2a1.7 1.7 0 0 1-3.4 0v-.2a1.7 1.7 0 0 0-2.9-1.2l-.1.1a1.7 1.7 0 0 1-2.4-2.4l.1-.1a1.7 1.7 0 0 0-1.2-2.9H4a1.7 1.7 0 0 1 0-3.4h.2a1.7 1.7 0 0 0 1.2-2.9l-.1-.1a1.7 1.7 0 0 1 2.4-2.4l.1.1a1.7 1.7 0 0 0 2.9-1.2V4a1.7 1.7 0 0 1 3.4 0v.2a1.7 1.7 0 0 0 2.9 1.2l.1-.1a1.7 1.7 0 0 1 2.4 2.4l-.1.1a1.7 1.7 0 0 0 1.2 2.9h.2a1.7 1.7 0 0 1 0 3.4h-.2a1.7 1.7 0 0 0-1.2.9Z"
                  stroke="currentColor"
                  strokeWidth="1.4"
                  strokeLinejoin="round"
                />
              </svg>
            </span>
            <h2>Configuración del sistema</h2>
          </div>

          <QuoteIdField onChange={setQuoteId} value={quoteId} />

          <div className="reminder">
            <span aria-hidden="true" className="reminder-icon">i</span>
            <p>
              ¿Quieres continuar una cotización? Ingresa su ID en este campo
              antes de empezar.
            </p>
          </div>
        </section>

        <div className="sidebar-spacer" />
        <div className="preview-status">
          <span aria-hidden="true" className="status-dot" />
          <span>Vista previa de interfaz</span>
        </div>
        <div className="footer-badge">SMARTQUOTER · DEMO</div>
      </aside>

      <section aria-label="Chat SmartQuoter" className="chat-panel" id="cotizador">
        <header className="topbar">
          <div className="mobile-brand">
            <span aria-hidden="true" className="brand-mark">
              <SparkleIcon />
            </span>
            <span className="brand-name">
              smart<span>quoter</span>
            </span>
          </div>
          <div className="topbar-context">
            <span className="context-indicator" />
            Asistente de cotizaciones
          </div>
          <button
            className="new-chat-button"
            onClick={() => setMessages([])}
            type="button"
          >
            <span aria-hidden="true">+</span>
            Nueva conversación
          </button>
        </header>

        <div className="chat-content">
          <div className="preview-notice" role="status">
            <span aria-hidden="true" className="notice-icon">i</span>
            <span>
              Modo demostración: los mensajes se quedan en esta página y no
              generan cotizaciones.
            </span>
          </div>

          {messages.length === 0 ? (
            <div className="welcome">
              <div aria-hidden="true" className="welcome-icon">
                <SparkleIcon />
              </div>
              <p className="welcome-kicker">TU ASISTENTE DE COMPRAS</p>
              <h1>
                Hola, ¿qué equipo
                <br />
                <span>estás buscando?</span>
              </h1>
              <p className="welcome-description">
                Cuéntame qué necesitas y te ayudaré a encontrar la mejor opción
                para tu proyecto.
              </p>

              <div className="suggestions-label">PRUEBA CON UNA IDEA</div>
              <div className="suggestions">
                {exampleRequests.map((request) => (
                  <button
                    className="suggestion"
                    key={request}
                    onClick={() => submitMessage(request)}
                    type="button"
                  >
                    {request}
                    <span aria-hidden="true">↗</span>
                  </button>
                ))}
              </div>
            </div>
          ) : (
            <div aria-live="polite" className="message-list">
              {messages.map((message) => (
                <article
                  className={`message message-${message.role}`}
                  key={message.id}
                >
                  {message.role === "assistant" && (
                    <span aria-hidden="true" className="message-avatar">
                      <SparkleIcon />
                    </span>
                  )}
                  <p>{message.content}</p>
                </article>
              ))}
            </div>
          )}

          <div className="composer-area">
            <details className="additional-fields">
              <summary>
                <span>Campos adicionales</span>
                <svg aria-hidden="true" viewBox="0 0 20 20" fill="none">
                  <path
                    d="m5 7.5 5 5 5-5"
                    stroke="currentColor"
                    strokeWidth="1.6"
                    strokeLinecap="round"
                    strokeLinejoin="round"
                  />
                </svg>
              </summary>
              <div className="additional-fields-content">
                <QuoteIdField onChange={setQuoteId} value={quoteId} />
                <p>
                  Si ya tienes un ID, se conservará en la configuración mientras
                  usas esta vista previa.
                </p>
              </div>
            </details>

            <form className="composer" onSubmit={handleSubmit}>
              <label className="visually-hidden" htmlFor="message-input">
                Describe el equipo que necesitas
              </label>
              <textarea
                id="message-input"
                onChange={(event) => setDraft(event.target.value)}
                placeholder="Describe el equipo o las especificaciones que necesitas..."
                rows={2}
                value={draft}
              />
              <div className="composer-footer">
                <span className="composer-hint">
                  <span aria-hidden="true">↵</span> Escribe un mensaje para
                  empezar
                </span>
                <button
                  aria-label="Mostrar mensaje en la vista previa"
                  className="send-button"
                  disabled={!draft.trim()}
                  type="submit"
                >
                  <SendIcon />
                </button>
              </div>
            </form>
            <p className="disclaimer">
              SmartQuoter puede cometer errores. Verifica los detalles antes de
              tomar una decisión.
            </p>
          </div>
        </div>
      </section>
    </main>
  );
}
