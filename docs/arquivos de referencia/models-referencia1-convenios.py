from django.db import models
from ckeditor.fields import RichTextField


class TimeStampedModel(models.Model):
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        abstract = True


class Area(TimeStampedModel):
    name = models.CharField("nome", max_length=100)
    code = models.SlugField("código", unique=True)
    active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "Área"
        verbose_name_plural = "Áreas"
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name


class Convenio(TimeStampedModel):
    name = models.CharField("nome", max_length=150)
    code = models.SlugField("código", unique=True)
    description = models.TextField("descrição", blank=True)
    contact_email = models.EmailField("e-mail de contato", blank=True)
    active = models.BooleanField(default=True)
    
    # System prompt customizado
    custom_system_prompt = models.TextField(
        blank=True,
        help_text=(
            "Prompt customizado para o assistente deste convênio.\n"
            "Variáveis disponíveis: {convenio_name}, {portal_url}, {plans_url}, {updated_at}\n"
            "Exemplo: 'Você atende o convênio {convenio_name}. Portal: {portal_url}'"
        )
    )
    
    # Variáveis dinâmicas para o system prompt
    portal_url = models.URLField(
        "URL do Portal do Convênio",
        blank=True,
        help_text="Ex: https://credenciado.amil.com.br/login"
    )
    plans_url = models.URLField(
        "URL da Página de Planos",
        blank=True,
        help_text="Ex: https://treinamento.femmeinova.com.br/convenio-e-planos/"
    )
    knowledge_base_updated_at = models.DateField(
        "Data da Última Atualização da Base",
        null=True,
        blank=True,
        help_text="Data da última atualização das informações deste convênio"
    )
    
    # Configurações de retrieval
    retrieval_top_k = models.PositiveIntegerField(
        default=10,
        help_text="Número de chunks a buscar (padrão: 10)"
    )
    retrieval_threshold = models.FloatField(
        default=0.7,
        help_text="Threshold de similaridade (0-1, padrão: 0.7)"
    )

    class Meta:
        verbose_name = "Convênio"
        verbose_name_plural = "Convênios"
        ordering = ["name"]

    def __str__(self) -> str:
        return self.name
    
    def get_system_prompt(self):
        """
        Retorna o system prompt (customizado ou padrão) com variáveis interpoladas
        
        Variáveis disponíveis:
        - {convenio_name}: Nome do convênio
        - {portal_url}: URL do portal do convênio
        - {plans_url}: URL da página de planos
        - {updated_at}: Data da última atualização (formato DD/MM/YYYY)
        """
        # Preparar variáveis para interpolação
        variables = {
            'convenio_name': self.name,
            'portal_url': self.portal_url or 'não disponível',
            'plans_url': self.plans_url or 'não disponível',
            'updated_at': self.knowledge_base_updated_at.strftime('%d/%m/%Y') if self.knowledge_base_updated_at else 'não informada',
        }
        
        if self.custom_system_prompt:
            # Interpolar variáveis no prompt customizado
            try:
                return self.custom_system_prompt.format(**variables)
            except KeyError as e:
                # Se houver variável não reconhecida, retorna o prompt sem interpolação
                print(f"Aviso: Variável {e} não encontrada no system prompt do convênio {self.name}")
                return self.custom_system_prompt
        
        # Prompt padrão
        return (
            f"Você é um assistente virtual do FEMME - Laboratório da Mulher.\n"
            f"Você está ajudando com dúvidas sobre o convênio {self.name}.\n\n"
            f"REGRAS IMPORTANTES:\n"
            f"1. Use APENAS o contexto fornecido para responder\n"
            f"2. Se a informação não estiver no contexto, diga que não tem essa informação disponível\n"
            f"3. Seja clara, objetiva e profissional\n"
            f"4. Cite as fontes quando relevante (ex: 'Segundo {self.name}...')\n"
            f"5. Se houver dúvidas complexas, sugira contato com o setor responsável\n"
        )


class Faq(TimeStampedModel):
    convenio = models.ForeignKey(
        Convenio,
        on_delete=models.CASCADE,
        related_name="faqs",
    )
    question = models.CharField("pergunta", max_length=255)
    answer = RichTextField("resposta", help_text="Use as ferramentas acima para formatar o texto")
    order = models.PositiveIntegerField(default=0)
    active = models.BooleanField(default=True)

    class Meta:
        verbose_name = "FAQ"
        verbose_name_plural = "FAQs"
        ordering = ["order", "question"]

    def __str__(self) -> str:
        return f"{self.convenio.name} - {self.question[:40]}"
