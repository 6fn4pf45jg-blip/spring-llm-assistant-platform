import { InputHTMLAttributes, TextareaHTMLAttributes } from "react";
import { cn } from "@/lib/cn";

export function Input({ className, ...props }: InputHTMLAttributes<HTMLInputElement>) {
  return (
    <input
      className={cn(
        "w-full rounded-lg border border-line bg-surface px-3 py-2 text-sm text-ink outline-none ring-accent/30 placeholder:text-muted focus:ring-2",
        className,
      )}
      {...props}
    />
  );
}

export function Textarea({ className, ...props }: TextareaHTMLAttributes<HTMLTextAreaElement>) {
  return (
    <textarea
      className={cn(
        "w-full rounded-lg border border-line bg-surface px-3 py-2 text-sm text-ink outline-none ring-accent/30 placeholder:text-muted focus:ring-2",
        className,
      )}
      {...props}
    />
  );
}

export function Label({ children }: { children: string }) {
  return <label className="mb-1.5 block text-sm font-medium text-ink">{children}</label>;
}
