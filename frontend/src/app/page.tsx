import { Button } from "@/components/ui/button";

export default function HomePage() {
  return (
    <main className="mx-auto flex min-h-screen max-w-2xl flex-col items-start justify-center gap-4 px-6 py-12">
      <h1 className="text-3xl font-semibold tracking-tight text-foreground">
        The PD Project
      </h1>
      <p className="text-base text-muted-foreground">
        Next.js, TypeScript, Tailwind CSS, and shadcn/ui starter is ready.
      </p>
      <Button type="button">Get Started</Button>
    </main>
  );
}
