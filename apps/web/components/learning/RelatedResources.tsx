import { ExternalLink } from "lucide-react";

import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Button } from "@/components/ui/button";

interface ResourceLink {
  title: string;
  url: string;
  type?: string;
}

interface RelatedResourcesProps {
  resources: ResourceLink[];
}

export function RelatedResources({ resources }: RelatedResourcesProps) {
  if (resources.length === 0) return null;

  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-base">Related learning resources</CardTitle>
      </CardHeader>
      <CardContent className="space-y-2">
        {resources.map((resource) => (
          <Button
            key={resource.url}
            asChild
            variant="outline"
            className="h-auto w-full justify-between whitespace-normal py-3 text-left"
          >
            <a href={resource.url} target="_blank" rel="noreferrer">
              <span>
                <span className="block text-sm font-medium">{resource.title}</span>
                {resource.type ? (
                  <span className="text-xs text-muted-foreground">{resource.type}</span>
                ) : null}
              </span>
              <ExternalLink className="size-4 shrink-0" />
            </a>
          </Button>
        ))}
      </CardContent>
    </Card>
  );
}
