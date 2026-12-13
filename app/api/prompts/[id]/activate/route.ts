import { NextResponse } from "next/server";
import { prisma } from "@/lib/prisma";

export async function POST(
  _request: Request,
  { params }: { params: Promise<{ id: string }> }
) {
  const { id } = await params;
  const prompt = await prisma.prompt.findUnique({ where: { id } });
  if (!prompt) return NextResponse.json({ error: "Prompt not found." }, { status: 404 });
  await prisma.prompt.updateMany({ where: { name: prompt.name }, data: { active: false } });
  const current = await prisma.prompt.update({ where: { id }, data: { active: true } });
  return NextResponse.json(current);
}
