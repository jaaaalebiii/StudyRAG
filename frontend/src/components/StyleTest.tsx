
import {
  GraduationCap,
  ArrowUpRight,
} from "lucide-react";

export default function StyleTest() {
  return (
    <div className="mx-auto my-6 max-w-md rounded-2xl
                    border border-line bg-surface p-6">

      <div className="mb-4 flex h-12 w-12
                      items-center justify-center
                      rounded-xl bg-raised">

        <GraduationCap
          className="h-7 w-7 text-accent"
        />

      </div>

      <h2 className="text-2xl font-semibold">
        StudyRAG
      </h2>

      <p className="mt-2 text-sm text-muted">
        Your documents. Your curiosity.
        Grounded answers.
      </p>

      <div className="mt-6 flex items-center
                      gap-2 rounded-xl bg-accent
                      px-4 py-3 font-medium text-background">

        Tailwind is working

        <ArrowUpRight size={18} />

      </div>

    </div>
  );
}
