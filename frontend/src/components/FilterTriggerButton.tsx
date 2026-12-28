import type { ReactNode } from "react";
import { ChevronDown } from "lucide-react";
import { Button, type ButtonProps } from "@/components/ui/button";
import { cn } from "@/lib/utils";

export interface FilterTriggerButtonProps extends Omit<ButtonProps, "children"> {
  label: string;
  leadingIcon?: ReactNode;
  trailingIcon?: ReactNode;
}

export function FilterTriggerButton({
  label,
  leadingIcon,
  trailingIcon,
  className,
  ...props
}: FilterTriggerButtonProps) {
  return (
    <Button
      type="button"
      variant="outline"
      size="sm"
      className={cn(
        "h-7 gap-1.5 rounded-md border-border bg-card px-2.5 text-xs font-normal uppercase tracking-wider text-muted-foreground shadow-xs hover:bg-secondary/60 hover:text-foreground",
        className,
      )}
      {...props}
    >
      {leadingIcon}
      <span>{label}</span>
      {trailingIcon ?? (
        <ChevronDown className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
      )}
    </Button>
  );
}
