import { NextResponse } from "next/server";
import { prisma } from "@/lib/prisma";

export async function GET() {
  const prompts = await prisma.prompt.findMany({
    orderBy: [{ updatedAt: "desc" }, { name: "asc" }],
  });
  return NextResponse.json({ prompts });
}

export async function POST(request: Request) {
  const body = await request.json();
  const name = String(body.name || "").trim().slice(0, 200);
  const text = String(body.text || "").trim();
  if (!name || !text) return NextResponse.json({ error: "Name and prompt text are required." }, { status: 400 });
  if (text.length > 100000) return NextResponse.json({ error: "Prompt text is too long." }, { status: 400 });

  const latest = await prisma.prompt.findFirst({
    where: { name },
    orderBy: { version: "desc" },
  });
  await prisma.prompt.updateMany({ where: { name }, data: { active: false } });
  const prompt = await prisma.prompt.create({
    data: {
      name,
      text,
      version: latest ? latest.version + 1 : 1,
      active: true,
      category: String(body.category || "General"),
      difficulty: String(body.difficulty || "Intermediate"),
      exampleInput: String(body.exampleInput || ""),
      exampleOutput: String(body.exampleOutput || ""),
    },
  });
  return NextResponse.json(prompt, { status: 201 });
}
