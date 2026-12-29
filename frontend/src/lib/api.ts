export type QuoteWorkflowResponse = {
  quote_id: string;
  status: string;
  proposal: unknown | null;
  approval_message: string | null;
  report: unknown | null;
};

const API_BASE_URL = (
  process.env.NEXT_PUBLIC_API_BASE_URL?.trim() || "http://127.0.0.1:8000"
).replace(/\/+$/, "");

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null;
}

function parseWorkflowResponse(value: unknown): QuoteWorkflowResponse {
  if (
    !isRecord(value) ||
    typeof value.quote_id !== "string" ||
    typeof value.status !== "string"
  ) {
    throw new Error("The API returned an invalid quote workflow response.");
  }

  return {
    quote_id: value.quote_id,
    status: value.status,
    proposal: value.proposal ?? null,
    approval_message:
      typeof value.approval_message === "string"
        ? value.approval_message
        : null,
    report: value.report ?? null,
  };
}

async function request(path: string, init?: RequestInit): Promise<unknown> {
  let response: Response;
  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      ...init,
      headers: {
        Accept: "application/json",
        ...init?.headers,
      },
    });
  } catch (error) {
    const reason = error instanceof Error ? `: ${error.message}` : "";
    throw new Error(`Could not connect to the SmartQuoter API${reason}`);
  }

  const payload: unknown = await response.json();
  if (!response.ok) {
    const detail =
      isRecord(payload) && typeof payload.detail === "string"
        ? payload.detail
        : JSON.stringify(payload);
    throw new Error(`API request failed (${response.status}): ${detail}`);
  }

  return payload;
}

export async function checkApiHealth(): Promise<void> {
  const response = await request("/health");
  if (!isRecord(response) || response.status !== "ok") {
    throw new Error("The SmartQuoter API health check failed.");
  }
}

export async function createQuote(
  requirements: string,
): Promise<QuoteWorkflowResponse> {
  const response = await request("/quotes", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ requirements }),
  });
  return parseWorkflowResponse(response);
}

export async function submitQuoteFeedback(
  quoteId: string,
  approved: boolean,
  feedback?: string,
): Promise<QuoteWorkflowResponse> {
  const trimmedFeedback = feedback?.trim();
  if (!approved && !trimmedFeedback) {
    throw new Error("Add feedback before requesting changes.");
  }

  const response = await request(
    `/quotes/${encodeURIComponent(quoteId)}/feedback`,
    {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        approved,
        ...(trimmedFeedback ? { feedback: trimmedFeedback } : {}),
      }),
    },
  );
  return parseWorkflowResponse(response);
}
