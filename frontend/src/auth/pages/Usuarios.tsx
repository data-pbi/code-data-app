import { useCallback, useEffect, useState, type FormEvent } from "react";
import { Loader2, Pencil, Plus, Trash2, UserPlus, X } from "lucide-react";
import { Card } from "@/core/components/ui/card";
import { Button } from "@/core/components/ui/button";
import { Input } from "@/core/components/ui/input";
import { Select } from "@/core/components/ui/select";
import { cn } from "@/core/lib/cn";
import { useAuth } from "@/auth/AuthContext";
import { CLIENTES } from "@/clients";
import { apiDelete, apiGet, apiPost, apiPut } from "@/core/lib/api";
import type { Papel, Usuario } from "@/core/types/api";

const ROTULO_PAPEL: Record<Papel, string> = {
  admin: "Administrador",
  gestor: "Gestor",
  cliente: "Cliente",
};

const AJUDA_PAPEL: Record<Papel, string> = {
  admin: "Gerencia usuários. Nunca vê dashboard.",
  gestor: "Escolhe qualquer dashboard na tela de seleção e comenta.",
  cliente: "Vê só o dashboard do cliente vinculado abaixo.",
};

function PapelBadge({ papel }: { papel: Papel }) {
  const cor: Record<Papel, string> = {
    admin: "bg-primary/15 text-primary-dark",
    gestor: "bg-gold/20 text-gold",
    cliente: "bg-muted text-muted-foreground",
  };
  return (
    <span className={cn("rounded px-2 py-0.5 text-[11px] font-medium", cor[papel])}>
      {ROTULO_PAPEL[papel]}
    </span>
  );
}

interface FormState {
  id: number | null; // null = criação
  usuario: string;
  nome: string;
  senha: string;
  papel: Papel;
  ativo: boolean;
  clienteSlug: string; // "" = nenhum — só usado quando papel === "cliente"
}

const FORM_VAZIO: FormState = {
  id: null,
  usuario: "",
  nome: "",
  senha: "",
  papel: "cliente",
  ativo: true,
  clienteSlug: "",
};

export function Usuarios() {
  const { usuario: eu } = useAuth();
  const [lista, setLista] = useState<Usuario[]>([]);
  const [carregando, setCarregando] = useState(true);
  const [form, setForm] = useState<FormState | null>(null);
  const [erro, setErro] = useState<string | null>(null);
  const [salvando, setSalvando] = useState(false);
  const [confirmarExcluir, setConfirmarExcluir] = useState<number | null>(null);

  const carregar = useCallback(async () => {
    setCarregando(true);
    try {
      setLista(await apiGet<Usuario[]>("/api/usuarios"));
    } catch (e) {
      setErro(e instanceof Error ? e.message : "Falha ao carregar usuários.");
    } finally {
      setCarregando(false);
    }
  }, []);

  useEffect(() => {
    carregar();
  }, [carregar]);

  function novo() {
    setErro(null);
    setForm({ ...FORM_VAZIO });
  }

  function editar(u: Usuario) {
    setErro(null);
    setForm({
      id: u.id, usuario: u.usuario, nome: u.nome, senha: "", papel: u.papel,
      ativo: u.ativo, clienteSlug: u.clienteSlug ?? "",
    });
  }

  function fechar() {
    setForm(null);
    setErro(null);
  }

  async function salvar(e: FormEvent) {
    e.preventDefault();
    if (!form) return;
    setErro(null);
    setSalvando(true);
    try {
      if (form.id == null) {
        const { status, body } = await apiPost<{ detail?: string }>("/api/usuarios", {
          usuario: form.usuario.trim(),
          nome: form.nome.trim(),
          senha: form.senha,
          papel: form.papel,
          clienteSlug: form.papel === "cliente" ? form.clienteSlug : null,
        });
        if (status !== 201) throw new Error(body?.detail ?? `Erro ${status}`);
      } else {
        const corpo: Record<string, unknown> = {
          nome: form.nome.trim(),
          papel: form.papel,
          ativo: form.ativo,
          // "" (não null) é o sinal de "limpar" que o backend espera — mesma
          // convenção de cargo/avatarUrl: null significa "não mexer no
          // campo", só "" vira NULL na coluna. Sem isso, trocar o papel pra
          // fora de "cliente" falha com 400 (o vínculo antigo nunca some).
          clienteSlug: form.papel === "cliente" ? form.clienteSlug || null : "",
        };
        if (form.senha) corpo.senha = form.senha;
        const { status, body } = await apiPut<{ detail?: string }>(
          `/api/usuarios/${form.id}`,
          corpo,
        );
        if (status !== 200) throw new Error(body?.detail ?? `Erro ${status}`);
      }
      fechar();
      await carregar();
    } catch (e2) {
      setErro(e2 instanceof Error ? e2.message : "Falha ao salvar.");
    } finally {
      setSalvando(false);
    }
  }

  async function excluir(id: number) {
    setErro(null);
    try {
      const { status, body } = await apiDelete<{ detail?: string }>(`/api/usuarios/${id}`);
      if (status !== 204) throw new Error(body?.detail ?? `Erro ${status}`);
      setConfirmarExcluir(null);
      await carregar();
    } catch (e) {
      setErro(e instanceof Error ? e.message : "Falha ao excluir.");
    }
  }

  return (
    <div>
      <div className="pb-4">
        <h1 className="text-xl font-bold text-foreground">Usuários</h1>
        <p className="text-sm text-muted-foreground">Gestão de acessos</p>
      </div>

      <div className="mb-4 flex items-center justify-between">
        <p className="text-sm text-muted-foreground">
          {lista.length} usuário{lista.length === 1 ? "" : "s"} cadastrado
          {lista.length === 1 ? "" : "s"}
        </p>
        {!form && (
          <Button size="sm" onClick={novo}>
            <UserPlus className="h-4 w-4" />
            Novo usuário
          </Button>
        )}
      </div>

      {erro && !form && (
        <p className="mb-4 rounded border border-bad/30 bg-bad/10 px-3 py-2 text-xs text-bad">
          {erro}
        </p>
      )}

      {form && (
        <Card className="mb-4 p-4">
          <div className="mb-3 flex items-center justify-between">
            <h2 className="text-sm font-semibold text-foreground">
              {form.id == null ? "Novo usuário" : `Editar: ${form.usuario}`}
            </h2>
            <button
              onClick={fechar}
              className="text-muted-foreground hover:text-foreground"
              aria-label="Fechar"
            >
              <X className="h-4 w-4" />
            </button>
          </div>

          <form onSubmit={salvar} className="grid gap-4 sm:grid-cols-2">
            {form.id == null && (
              <Input
                id="f-usuario"
                label="Usuário (login)"
                value={form.usuario}
                onChange={(e) => setForm({ ...form, usuario: e.target.value })}
                autoComplete="off"
                required
              />
            )}
            <Input
              id="f-nome"
              label="Nome"
              value={form.nome}
              onChange={(e) => setForm({ ...form, nome: e.target.value })}
              required
            />
            <Input
              id="f-senha"
              label={form.id == null ? "Senha (mín. 8)" : "Nova senha (em branco = manter)"}
              type="password"
              value={form.senha}
              onChange={(e) => setForm({ ...form, senha: e.target.value })}
              autoComplete="new-password"
              minLength={form.id == null ? 8 : undefined}
              required={form.id == null}
            />
            <Select
              label="Perfil"
              value={form.papel}
              onChange={(e) => {
                const papel = e.target.value as Papel;
                // limpa o vínculo ao sair de "cliente" — evita mandar um
                // clienteSlug de uma seleção anterior por engano
                setForm({ ...form, papel, clienteSlug: papel === "cliente" ? form.clienteSlug : "" });
              }}
            >
              <option value="cliente">Cliente</option>
              <option value="gestor">Gestor</option>
              <option value="admin">Administrador</option>
            </Select>

            {form.papel === "cliente" && (
              <Select
                label="Cliente vinculado"
                required
                value={form.clienteSlug}
                onChange={(e) => setForm({ ...form, clienteSlug: e.target.value })}
              >
                <option value="">Selecione…</option>
                {Object.values(CLIENTES).map((c) => (
                  <option key={c.slug} value={c.slug}>
                    {c.nome}
                    {c.status === "em_construcao" ? " (em desenvolvimento)" : ""}
                  </option>
                ))}
              </Select>
            )}

            <p className="text-[11px] text-muted-foreground sm:col-span-2">
              {AJUDA_PAPEL[form.papel]}
            </p>

            {form.id != null && (
              <label className="flex items-center gap-2 text-sm text-foreground sm:col-span-2">
                <input
                  type="checkbox"
                  checked={form.ativo}
                  onChange={(e) => setForm({ ...form, ativo: e.target.checked })}
                  className="h-4 w-4 rounded border-border accent-primary"
                />
                Usuário ativo (pode entrar)
              </label>
            )}

            {erro && (
              <p className="rounded border border-bad/30 bg-bad/10 px-3 py-2 text-xs text-bad sm:col-span-2">
                {erro}
              </p>
            )}

            <div className="flex gap-2 sm:col-span-2">
              <Button type="submit" size="sm" disabled={salvando}>
                {salvando ? <Loader2 className="h-4 w-4 animate-spin" /> : <Plus className="h-4 w-4" />}
                {form.id == null ? "Criar" : "Salvar"}
              </Button>
              <Button type="button" variant="outline" size="sm" onClick={fechar}>
                Cancelar
              </Button>
            </div>
          </form>
        </Card>
      )}

      <Card className="overflow-hidden">
        {carregando ? (
          <div className="flex items-center justify-center gap-2 p-8 text-sm text-muted-foreground">
            <Loader2 className="h-4 w-4 animate-spin" />
            Carregando…
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-border text-left text-xs text-muted-foreground">
                  <th className="px-4 py-2 font-medium">Usuário</th>
                  <th className="px-4 py-2 font-medium">Nome</th>
                  <th className="px-4 py-2 font-medium">Perfil</th>
                  <th className="px-4 py-2 font-medium">Cliente</th>
                  <th className="px-4 py-2 font-medium">Status</th>
                  <th className="px-4 py-2 font-medium">Criado em</th>
                  <th className="px-4 py-2 text-right font-medium">Ações</th>
                </tr>
              </thead>
              <tbody>
                {lista.map((u) => (
                  <tr key={u.id} className="border-b border-border last:border-0">
                    <td className="px-4 py-2 font-medium text-foreground">
                      {u.usuario}
                      {eu?.id === u.id && (
                        <span className="ml-1.5 text-[11px] text-muted-foreground">(você)</span>
                      )}
                    </td>
                    <td className="px-4 py-2 text-foreground">{u.nome}</td>
                    <td className="px-4 py-2">
                      <PapelBadge papel={u.papel} />
                    </td>
                    <td className="px-4 py-2 text-xs text-muted-foreground">
                      {u.clienteSlug ? (CLIENTES[u.clienteSlug]?.nome ?? u.clienteSlug) : "—"}
                    </td>
                    <td className="px-4 py-2">
                      <span
                        className={cn(
                          "text-xs",
                          u.ativo ? "text-good" : "text-muted-foreground",
                        )}
                      >
                        {u.ativo ? "Ativo" : "Inativo"}
                      </span>
                    </td>
                    <td className="px-4 py-2 text-xs text-muted-foreground">
                      {u.criadoEm.slice(0, 10)}
                    </td>
                    <td className="px-4 py-2">
                      {confirmarExcluir === u.id ? (
                        <div className="flex items-center justify-end gap-2">
                          <span className="text-xs text-muted-foreground">Excluir?</span>
                          <Button size="sm" variant="outline" onClick={() => excluir(u.id)}>
                            Sim
                          </Button>
                          <Button
                            size="sm"
                            variant="ghost"
                            onClick={() => setConfirmarExcluir(null)}
                          >
                            Não
                          </Button>
                        </div>
                      ) : (
                        <div className="flex items-center justify-end gap-1">
                          <button
                            onClick={() => editar(u)}
                            className="rounded p-1.5 text-muted-foreground hover:bg-muted hover:text-foreground"
                            aria-label={`Editar ${u.usuario}`}
                          >
                            <Pencil className="h-4 w-4" />
                          </button>
                          <button
                            onClick={() => setConfirmarExcluir(u.id)}
                            disabled={eu?.id === u.id}
                            className="rounded p-1.5 text-muted-foreground hover:bg-muted hover:text-bad disabled:opacity-30 disabled:hover:bg-transparent"
                            aria-label={`Excluir ${u.usuario}`}
                            title={eu?.id === u.id ? "Você não pode excluir a própria conta" : undefined}
                          >
                            <Trash2 className="h-4 w-4" />
                          </button>
                        </div>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </div>
  );
}
