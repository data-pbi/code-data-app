import { Download, FileText, Loader2, Play } from "lucide-react";
import { Topbar } from "@/core/components/layout/Topbar";
import { Button } from "@/core/components/ui/button";
import { Progress } from "@/core/components/ui/progress";
import { PipelineSteps } from "@/clients/lutiner/components/relatorios/PipelineSteps";
import { Card, CardContent, CardHeader, CardTitle } from "@/core/components/ui/card";
import { useJob } from "@/core/hooks/useJob";
import { cn } from "@/core/lib/cn";

export function Relatorios() {
  const { status, disparar, erroDisparo, rodando } = useJob();

  const podeBaixar = status?.estado === "done";
  const excelPronto = Boolean(status?.arquivos.excel);
  const pdfPronto = Boolean(status?.arquivos.pdf);

  return (
    <div>
      <Topbar
        titulo="Relatórios"
        subtitulo="Automação do fechamento: ETL, Excel de resultado e PDF"
      />

      <div className="grid grid-cols-1 gap-4 xl:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle>Gerar resultado da matriz</CardTitle>
          </CardHeader>
          <CardContent className="flex flex-col gap-4">
            <p className="text-sm text-muted-foreground">
              Executa o mesmo fluxo do <code>gerar_resultado_matriz.bat</code>:
              regenera os 19 CSVs do modelo (planilhas_padrao), gera a planilha
              “Resultado matriz.xlsx” com as validações do DRE e exporta o PDF
              das abas de Resultado.
            </p>

            <div className="flex flex-wrap items-center gap-3">
              <Button onClick={disparar} disabled={rodando} size="lg">
                {rodando ? (
                  <Loader2 className="h-4 w-4 animate-spin" aria-hidden />
                ) : (
                  <Play className="h-4 w-4" aria-hidden />
                )}
                {rodando ? "Gerando relatório..." : "Gerar relatório"}
              </Button>

              <a
                href={podeBaixar && excelPronto ? "/api/jobs/relatorio/download/excel" : undefined}
                aria-disabled={!podeBaixar || !excelPronto}
              >
                <Button variant="outline" disabled={!podeBaixar || !excelPronto}>
                  <Download className="h-4 w-4" aria-hidden /> Excel
                </Button>
              </a>
              <a
                href={podeBaixar && pdfPronto ? "/api/jobs/relatorio/download/pdf" : undefined}
                aria-disabled={!podeBaixar || !pdfPronto}
              >
                <Button variant="outline" disabled={!podeBaixar || !pdfPronto}>
                  <FileText className="h-4 w-4" aria-hidden /> PDF
                </Button>
              </a>
            </div>

            {erroDisparo && <p className="text-sm text-bad">{erroDisparo}</p>}

            <div className="border-t border-border pt-4">
              <PipelineSteps status={status} />
            </div>

            {status && status.estado !== "idle" && (
              <div className="flex flex-col gap-2">
                <div className="flex items-center justify-between text-xs">
                  <span
                    className={cn(
                      "font-medium",
                      status.estado === "error"
                        ? "text-bad"
                        : status.estado === "done"
                          ? "text-good"
                          : "text-foreground",
                    )}
                  >
                    {status.estado === "running"
                      ? "Processando..."
                      : status.estado === "done"
                        ? "Concluído com sucesso"
                        : status.estado === "error"
                          ? `Falhou: ${status.erro}`
                          : ""}
                  </span>
                  <span className="tabular-nums text-muted-foreground">
                    {status.progresso}%
                  </span>
                </div>
                <Progress value={status.progresso} />
                {status.inicio && (
                  <p className="text-xs text-muted-foreground">
                    Início: {status.inicio.replace("T", " ")}
                    {status.fim ? ` · Fim: ${status.fim.replace("T", " ")}` : ""}
                  </p>
                )}
              </div>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle>Log de execução</CardTitle>
          </CardHeader>
          <CardContent>
            {status?.logs.length ? (
              <pre className="max-h-96 overflow-auto rounded bg-muted p-3 text-xs leading-relaxed text-foreground/90">
                {status.logs.join("\n")}
              </pre>
            ) : (
              <p className="text-sm text-muted-foreground">
                Nenhuma execução nesta sessão ainda. Ao gerar o relatório, o log
                de cada etapa aparece aqui em tempo real.
              </p>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
