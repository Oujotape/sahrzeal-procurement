export interface HealthResponse {
  status: string;
  environment: string;
}

export async function fetchHealth(): Promise<HealthResponse> {
  const response = await fetch("/health");
  if (!response.ok) {
    throw new Error(`API respondeu com status ${response.status}`);
  }
  return (await response.json()) as HealthResponse;
}
