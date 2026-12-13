"use client";

import { useCallback, useEffect, useState } from "react";

export type Prompt = {
  id: string;
  name: string;
  text: string;
  version: number;
  active: boolean;
  category: string;
  difficulty: string;
  exampleInput: string;
  exampleOutput: string;
  ratingCount: number;
  ratingSum: number;
  createdAt: string;
  updatedAt: string;
};

type PromptInput = {
  name: string;
  text: string;
  category?: string;
  difficulty?: string;
  exampleInput?: string;
  exampleOutput?: string;
};

export function usePrompts() {
  const [prompts, setPrompts] = useState<Prompt[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const load = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const response = await fetch("/api/prompts", { cache: "no-store" });
      if (!response.ok) throw new Error("Prompt library could not be loaded.");
      const body = await response.json();
      setPrompts(body.prompts);
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Prompt library could not be loaded.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const save = useCallback(async (input: PromptInput) => {
    const response = await fetch("/api/prompts", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(input),
    });
    const body = await response.json();
    if (!response.ok) throw new Error(body.error || "Prompt could not be saved.");
    await load();
    return body as Prompt;
  }, [load]);

  const activate = useCallback(async (id: string) => {
    const response = await fetch(`/api/prompts/${id}/activate`, { method: "POST" });
    const body = await response.json();
    if (!response.ok) throw new Error(body.error || "Prompt could not be activated.");
    await load();
    return body as Prompt;
  }, [load]);

  const rate = useCallback(async (id: string, rating: number) => {
    const response = await fetch(`/api/prompts/${id}/rate`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ rating }),
    });
    const body = await response.json();
    if (!response.ok) throw new Error(body.error || "Rating could not be saved.");
    await load();
    return body as { rating: number; ratingCount: number };
  }, [load]);

  return { prompts, loading, error, reload: load, save, activate, rate };
}
