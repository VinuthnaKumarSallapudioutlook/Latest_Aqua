type UnknownRecord = Record<string, unknown>;

const isRecord = (value: unknown): value is UnknownRecord => typeof value === "object" && value !== null;

const maybeString = (value: unknown): string | undefined => (typeof value === "string" && value.trim() ? value : undefined);

export function getApiErrorMessage(error: unknown): string | undefined {
  if (typeof error === "string") return maybeString(error);

  if (!isRecord(error)) return undefined;

  const message = maybeString(error.message);
  if (message) return message;

  const response = isRecord(error.response) ? error.response : undefined;
  const responseData = response ? response.data : undefined;
  const stringData = maybeString(responseData);
  if (stringData) return stringData;

  const data = response && isRecord(responseData) ? responseData : undefined;
  if (!data) return undefined;

  const directDetail = maybeString(data.detail);
  if (directDetail) return directDetail;

  const directMessage = maybeString(data.message);
  if (directMessage) return directMessage;

  const detail = data.detail;
  if (isRecord(detail)) {
    const objectDetailMessage = maybeString(detail.msg) || maybeString(detail.message);
    if (objectDetailMessage) return objectDetailMessage;
  }
  if (Array.isArray(detail) && detail.length > 0) {
    for (const item of detail) {
      if (!isRecord(item)) continue;
      const itemMessage = maybeString(item.msg) || maybeString(item.message);
      if (!itemMessage) continue;

      const loc = item.loc;
      if (Array.isArray(loc) && loc.length > 0) {
        const last = loc[loc.length - 1];
        const field = typeof last === "string" ? last : undefined;
        if (field) return `${field}: ${itemMessage}`;
      }

      return itemMessage;
    }
  }

  return undefined;
}
