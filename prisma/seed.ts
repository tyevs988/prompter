import { PrismaClient } from "@prisma/client";

const prisma = new PrismaClient();

const templates = [
  ["Writing assistant", "Improve the text below for clarity, tone, and flow while preserving the original meaning.", "Writing", "Beginner"],
  ["Code reviewer", "Review the code below for correctness, security, performance, maintainability, and missing tests.", "Engineering", "Advanced"],
  ["SQL query writer", "Write a safe, efficient SQL query for the request below and explain its key steps.", "Data", "Intermediate"],
  ["Meeting summarizer", "Summarize decisions, open questions, risks, owners, and next actions from the notes below.", "Productivity", "Beginner"],
  ["Data analyst", "Analyze the data below, identify important trends and anomalies, show evidence, and suggest next analysis.", "Data", "Advanced"],
  ["Product requirements", "Turn the rough idea below into goals, users, requirements, non-goals, metrics, risks, and open decisions.", "Product", "Intermediate"],
  ["Customer response", "Draft an empathetic, specific customer response that acknowledges impact and names the next step.", "Support", "Beginner"],
  ["System prompt builder", "Create a durable system prompt with role, objective, rules, context, and response format.", "General", "Advanced"],
  ["Landing page copy", "Write focused landing page copy with a value proposition, proof, objections, FAQ, and call to action.", "Content", "Intermediate"],
  ["Job description", "Create an inclusive, clear job description with outcomes, responsibilities, and qualifications.", "Product", "Intermediate"],
  ["Lesson plan", "Create a practical lesson plan with goals, activities, formative checks, accessibility, and recap.", "Education", "Beginner"],
  ["Research synthesizer", "Synthesize the supplied sources while separating evidence, disagreement, assumptions, and gaps.", "Research", "Advanced"]
];

async function main() {
  if ((await prisma.prompt.count()) === 0) {
    for (let index = 0; index < 12; index += 1) {
      const [baseName, text, category, difficulty] = templates[index];
      for (let variant = 1; variant <= 11; variant += 1) {
        const name = variant === 1 ? baseName : `${baseName} — ${["Starter", "Team", "Expert", "Fast", "Detailed", "Checklist", "Strategy", "Review", "Template", "Guide", "Pro"][variant - 2]}`;
        await prisma.prompt.create({
          data: {
            name,
            text: variant === 1 ? text : `${text} Adapt the result for a ${["beginner", "team", "expert", "fast-moving", "detail-oriented", "checklist-based", "strategic", "review", "reusable", "instructional", "professional"][variant - 2]} use case.`,
            category,
            difficulty,
            exampleInput: "Provide the relevant task details, audience, constraints, and source material.",
            exampleOutput: "A structured, accurate, and actionable response tailored to those inputs."
          }
        });
      }
    }
  }
}

main().finally(() => prisma.$disconnect());
