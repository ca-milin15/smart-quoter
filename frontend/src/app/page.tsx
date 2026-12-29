"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import type { FormEvent } from "react";
import {
  checkApiHealth,
  createQuote,
  submitQuoteFeedback,
} from "@/lib/api";
import type { QuoteWorkflowResponse } from "@/lib/api";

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
}: {
  value: string;
}) {
  return (
    <label className="field-label">
      ID cotizacion
      <input
        autoComplete="off"
        className="quote-input"
        readOnly
        placeholder="00000000-0000-0000-0000-000000000000"
        spellCheck={false}
        value={value}
      />
    </label>
  );
}

function formatWorkflowDetail(value: unknown): string {
  if (typeof value === "string") return value;
  return JSON.stringify(value, null, 2) ?? String(value);
}

function getErrorMessage(error: unknown): string {
  return error instanceof Error ? error.message : "Ocurrió un error inesperado.";
}

export default function Home() {
  const [quoteId, setQuoteId] = useState("");
  const [draft, setDraft] = useState("");
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [workflow, setWorkflow] = useState<QuoteWorkflowResponse | null>(null);
  const [feedbackDraft, setFeedbackDraft] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [apiStatus, setApiStatus] = useState<
    "checking" | "connected" | "unavailable"
  >("checking");
  const nextMessageId = useRef(0);

  useEffect(() => {
    let active = true;
    void checkApiHealth()
      .then(() => {
        if (active) setApiStatus("connected");
      })
      .catch(() => {
        if (active) setApiStatus("unavailable");
      });

    return () => {
      active = false;
    };
  }, []);

  async function submitMessage(text: string) {
    const content = text.trim();
    if (!content || isLoading || workflow?.status === "awaiting_approval") {
      return;
    }

    const userMessageId = ++nextMessageId.current;
    setMessages((current) => [
      ...current,
      { id: userMessageId, role: "user", content },
    ]);
    setDraft("");
    setError(null);
    setIsLoading(true);

    try {
      const response = await createQuote(content);
      setQuoteId(response.quote_id);
      setWorkflow(response);
      setMessages((current) => [
        ...current,
        {
          id: ++nextMessageId.current,
          role: "assistant",
          content:
            response.approval_message ??
            `Cotización iniciada. Estado: ${response.status}.`,
        },
      ]);
    } catch (requestError) {
      setError(getErrorMessage(requestError));
    } finally {
      setIsLoading(false);
    }
  }

  async function sendFeedback(approved: boolean) {
    if (!workflow || isLoading) return;

    const feedback = feedbackDraft.trim();
    setError(null);
    setIsLoading(true);

    try {
      const response = await submitQuoteFeedback(
        workflow.quote_id,
        approved,
        feedback,
      );
      setWorkflow(response);
      setFeedbackDraft("");
      setMessages((current) => [
        ...current,
        {
          id: ++nextMessageId.current,
          role: "user",
          content: approved
            ? "Aprobar cotización"
            : `Solicitar cambios: ${feedback}`,
        },
        {
          id: ++nextMessageId.current,
          role: "assistant",
          content:
            response.approval_message ??
            `Cotización actualizada. Estado: ${response.status}.`,
        },
      ]);
    } catch (requestError) {
      setError(getErrorMessage(requestError));
    } finally {
      setIsLoading(false);
    }
  }

  function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    void submitMessage(draft);
  }

  const waitingForDecision = workflow?.status === "awaiting_approval";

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

          <QuoteIdField value={quoteId} />

          <div className="reminder">
            <span aria-hidden="true" className="reminder-icon">i</span>
            <p>
              El identificador se asigna al iniciar una cotización y aparece
              aquí.
            </p>
          </div>
        </section>

        <div className="sidebar-spacer" />
        <div className="preview-status">
          <span
            aria-hidden="true"
            className={`status-dot status-${apiStatus}`}
          />
          <span>
            {apiStatus === "checking"
              ? "Conectando con la API..."
              : apiStatus === "connected"
                ? "API conectada"
                : "API no disponible"}
          </span>
        </div>
        <div className="footer-badge">SMARTQUOTER</div>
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
            onClick={() => {
              setMessages([]);
              setWorkflow(null);
              setQuoteId("");
              setFeedbackDraft("");
              setError(null);
            }}
            type="button"
          >
            <span aria-hidden="true">+</span>
            Nueva conversación
          </button>
        </header>

        <div className="chat-content">
          <div
            className={`preview-notice api-notice api-notice-${apiStatus}`}
            role="status"
          >
            <span aria-hidden="true" className="notice-icon">i</span>
            <span>
              {apiStatus === "checking"
                ? "Comprobando la conexión con SmartQuoter API..."
                : apiStatus === "connected"
                  ? "Conectado con SmartQuoter API. Las solicitudes se envían al backend."
                  : "No se pudo conectar con la API. Inicia backend\\scripts\\start-local.ps1 y revisa NEXT_PUBLIC_API_BASE_URL."}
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
                    disabled={isLoading || waitingForDecision}
                    key={request}
                    onClick={() => void submitMessage(request)}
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

          {workflow && (
            <section
              aria-busy={isLoading}
              aria-label="Estado de la cotización"
              className="workflow-card"
            >
              <div className="workflow-heading">
                <div>
                  <p className="workflow-kicker">COTIZACIÓN</p>
                  <h2>{workflow.status}</h2>
                </div>
                <code>{workflow.quote_id}</code>
              </div>
              {workflow.approval_message && (
                <p className="workflow-message">{workflow.approval_message}</p>
              )}
              {workflow.proposal !== null && (
                <div className="workflow-section">
                  <h3>Propuesta</h3>
                  <pre>{formatWorkflowDetail(workflow.proposal)}</pre>
                </div>
              )}
              {workflow.status === "awaiting_approval" && (
                <div className="decision-panel">
                  <label className="field-label" htmlFor="feedback-input">
                    Comentarios o cambios solicitados
                    <textarea
                      id="feedback-input"
                      onChange={(event) => setFeedbackDraft(event.target.value)}
                      placeholder="Describe qué quieres ajustar..."
                      rows={3}
                      value={feedbackDraft}
                    />
                  </label>
                  <div className="decision-actions">
                    <button
                      className="decision-button decision-button-secondary"
                      disabled={isLoading || !feedbackDraft.trim()}
                      onClick={() => void sendFeedback(false)}
                      type="button"
                    >
                      {isLoading ? "Enviando..." : "Solicitar cambios"}
                    </button>
                    <button
                      className="decision-button"
                      disabled={isLoading}
                      onClick={() => void sendFeedback(true)}
                      type="button"
                    >
                      {isLoading ? "Enviando..." : "Aprobar"}
                    </button>
                  </div>
                </div>
              )}
              {workflow.report !== null && (
                <div className="workflow-section">
                  <h3>Informe</h3>
                  <pre>{formatWorkflowDetail(workflow.report)}</pre>
                </div>
              )}
            </section>
          )}

          {error && (
            <p className="api-error" role="alert">
              {error}
            </p>
          )}

          <div className="composer-area">
            <form className="composer" onSubmit={handleSubmit}>
              <label className="visually-hidden" htmlFor="message-input">
                Describe el equipo que necesitas
              </label>
              <textarea
                disabled={isLoading || waitingForDecision}
                id="message-input"
                onChange={(event) => setDraft(event.target.value)}
                placeholder={
                  waitingForDecision
                    ? "Responde a la propuesta antes de iniciar otra cotización..."
                    : "Describe el equipo o las especificaciones que necesitas..."
                }
                rows={2}
                value={draft}
              />
              <div className="composer-footer">
                <span className="composer-hint">
                  <span aria-hidden="true">↵</span>
                  {isLoading
                    ? "Esperando respuesta del backend..."
                    : "Escribe un mensaje para empezar"}
                </span>
                <button
                  aria-label="Enviar solicitud de cotización"
                  className="send-button"
                  disabled={
                    !draft.trim() || isLoading || waitingForDecision
                  }
                  type="submit"
                >
                  <SendIcon />
                </button>
              </div>
            </form>
            <p className="disclaimer">
              SmartQuoter puede cometer errores. Verifica los detalles antes
              de aprobar una cotización.
            </p>
          </div>
        </div>
      </section>
    </main>
  );
}
