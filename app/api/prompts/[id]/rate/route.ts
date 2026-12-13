import { NextResponse } from "next/server";
import { prisma } from "@/lib/prisma";

export async function POST(
  request: Request,
  { params }: { params: Promise<{ id: string }> }
) {
  const { id } = await params;
  const body = await request.json();
  const rating = Number(body.rating);
  if (!Number.isInteger(rating) || rating < 1 || rating > 5) {
    return NextResponse.json({ error: "Rating must be from 1 to 5." }, { status: 400 });
  }
  const prompt = await prisma.prompt.findUnique({ where: { id } });
  if (!prompt) return NextResponse.json({ error: "Prompt not found." }, { status: 404 });
  const updated = await prisma.prompt.update({
    where: { id },
    data: { ratingCount: { increment: 1 }, ratingSum: { increment: rating } },
  });
  return NextResponse.json({
    rating: updated.ratingSum / updated.ratingCount,
    ratingCount: updated.ratingCount,
  });
}
