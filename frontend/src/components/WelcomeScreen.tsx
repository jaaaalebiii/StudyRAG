
import {
  GraduationCap,
  BookOpen,
  GitCompare,
  ClipboardList,
  Calculator,
  ArrowUpRight,
} from "lucide-react";

interface Props {
  onPromptSelect: (prompt: string) => void;
}

const suggestions = [
  {
    icon: BookOpen,
    title: "Learn a concept",
    description: "Break down difficult topics",
    prompt: "Explain the concept of ",
  },
  {
    icon: GitCompare,
    title: "Compare concepts",
    description: "Understand key differences",
    prompt: "Explain the difference between ",
  },
  {
    icon: ClipboardList,
    title: "Prepare for exams",
    description: "Create exam-ready answers",
    prompt: "Give me a 5-mark exam answer on ",
  },
  {
    icon: Calculator,
    title: "Understand formulas",
    description: "Learn with numerical examples",
    prompt: "Explain the formula and give an example of ",
  },
];

export default function WelcomeScreen({
  onPromptSelect,
}: Props) {
  return (
    <div className="mx-auto flex min-h-full
                    max-w-3xl flex-col
                    justify-center px-5 py-12">

      <div className="mb-10 text-center">

        <div className="mx-auto mb-6 flex h-20 w-20
                        items-center justify-center
                        rounded-3xl bg-surface">
          <GraduationCap
            size={42}
            className="text-accent"
          />
        </div>

        <h2 className="text-3xl font-semibold
                       tracking-tight md:text-4xl">
          What are we learning today?
        </h2>

        <p className="mt-4 text-muted">
          Your documents. Your curiosity.
          Grounded answers.
        </p>

      </div>

      <div className="grid grid-cols-1 gap-3
                      sm:grid-cols-2">

        {suggestions.map((item) => {
          const Icon = item.icon;

          return (
            <button
              key={item.title}
              onClick={() =>
                onPromptSelect(item.prompt)
              }
              className="group rounded-2xl
                         border border-line
                         bg-surface p-5 text-left
                         transition-all
                         hover:border-accent/50
                         hover:bg-raised"
            >
              <div className="flex items-center
                              justify-between">

                <Icon
                  size={23}
                  className="text-accent"
                />

                <ArrowUpRight
                  size={16}
                  className="text-muted
                             opacity-0 transition
                             group-hover:opacity-100"
                />
              </div>

              <h3 className="mt-4 font-medium">
                {item.title}
              </h3>

              <p className="mt-1 text-sm text-muted">
                {item.description}
              </p>
            </button>
          );
        })}

      </div>
    </div>
  );
}
