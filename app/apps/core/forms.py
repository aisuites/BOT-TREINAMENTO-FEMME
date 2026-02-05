"""
Forms para gestão de convênios e chunks.

Formulários customizados para interface de gestores.
"""

from django import forms
from django.core.exceptions import ValidationError
from ckeditor.widgets import CKEditorWidget

from .models import Convenio, KnowledgeChunk


class ConvenioForm(forms.ModelForm):
    """Formulário para criar/editar convênios."""
    
    class Meta:
        model = Convenio
        fields = [
            'name',
            'code',
            'description',
            'contact_email',
            'contact_phone',
            'portal_url',
            'plans_url',
        ]
        widgets = {
            'name': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Ex: Unimed, Bradesco Saúde',
            }),
            'code': forms.NumberInput(attrs={
                'class': 'form-control',
                'placeholder': 'Código numérico (1-99999)',
                'min': 1,
                'max': 99999,
            }),
            'description': forms.Textarea(attrs={
                'class': 'form-control',
                'rows': 3,
                'placeholder': 'Descrição geral do convênio (opcional)',
            }),
            'contact_email': forms.EmailInput(attrs={
                'class': 'form-control',
                'placeholder': 'email@convenio.com.br',
            }),
            'contact_phone': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': '0800 123 4567',
            }),
            'portal_url': forms.URLInput(attrs={
                'class': 'form-control',
                'placeholder': 'https://portal.convenio.com.br',
            }),
            'plans_url': forms.URLInput(attrs={
                'class': 'form-control',
                'placeholder': 'https://planos.convenio.com.br',
            }),
        }
        labels = {
            'name': 'Nome do Convênio',
            'code': 'Código',
            'description': 'Descrição',
            'contact_email': 'E-mail de Contato',
            'contact_phone': 'Telefone de Contato',
            'portal_url': 'URL do Portal',
            'plans_url': 'URL de Planos',
        }
        help_texts = {
            'name': 'Nome oficial do convênio',
            'code': 'Código numérico único de 1 a 5 dígitos',
            'contact_email': 'E-mail para dúvidas sobre este convênio',
            'contact_phone': 'Telefone do convênio (ex: 0800)',
            'portal_url': 'Portal do credenciado',
            'plans_url': 'Página com informações de planos',
        }
    
    def clean_code(self):
        """Valida código único."""
        code = self.cleaned_data.get('code')
        
        # Verificar se já existe (exceto se for edição do mesmo)
        qs = Convenio.objects.filter(code=code)
        if self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        
        if qs.exists():
            raise ValidationError(f'Código {code} já está em uso por outro convênio.')
        
        return code
    
    def clean_name(self):
        """Valida nome único."""
        name = self.cleaned_data.get('name')
        
        # Verificar se já existe (exceto se for edição do mesmo)
        qs = Convenio.objects.filter(name__iexact=name)
        if self.instance.pk:
            qs = qs.exclude(pk=self.instance.pk)
        
        if qs.exists():
            raise ValidationError(f'Já existe um convênio com o nome "{name}".')
        
        return name


class ConvenioCreateForm(forms.Form):
    """Formulário simplificado para criar convênio (apenas nome e código)."""
    
    name = forms.CharField(
        label='Nome do Convênio',
        max_length=150,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Ex: Unimed, Bradesco Saúde',
            'autofocus': True,
        }),
        help_text='Nome oficial do convênio'
    )
    
    code = forms.IntegerField(
        label='Código',
        min_value=1,
        max_value=99999,
        widget=forms.NumberInput(attrs={
            'class': 'form-control',
            'placeholder': 'Código numérico (1-99999)',
        }),
        help_text='Código numérico único de 1 a 5 dígitos'
    )
    
    def clean_code(self):
        """Valida código único."""
        code = self.cleaned_data.get('code')
        
        if Convenio.objects.filter(code=code).exists():
            raise ValidationError(f'Código {code} já está em uso.')
        
        return code
    
    def clean_name(self):
        """Valida nome único."""
        name = self.cleaned_data.get('name')
        
        if Convenio.objects.filter(name__iexact=name).exists():
            raise ValidationError(f'Já existe um convênio com o nome "{name}".')
        
        return name


class ChunkForm(forms.ModelForm):
    """Formulário para editar chunks."""
    
    class Meta:
        model = KnowledgeChunk
        fields = [
            'title',
            'content',
            'tags',
            'active',
        ]
        widgets = {
            'title': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Título do chunk',
            }),
            'content': CKEditorWidget(attrs={
                'class': 'form-control',
            }),
            'tags': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Tags separadas por vírgula (ex: exames, cobertura)',
            }),
            'active': forms.CheckboxInput(attrs={
                'class': 'form-check-input',
            }),
        }
        labels = {
            'title': 'Título',
            'content': 'Conteúdo',
            'tags': 'Tags',
            'active': 'Ativo',
        }
        help_texts = {
            'title': 'Título descritivo do chunk',
            'content': 'Conteúdo completo do conhecimento',
            'tags': 'Tags para categorização (separadas por vírgula)',
            'active': 'Desmarque para desativar este chunk',
        }


class ChunkCreateForm(forms.Form):
    """Formulário para criar chunk específico."""
    
    title = forms.CharField(
        label='Título',
        max_length=200,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Título do chunk específico',
            'autofocus': True,
        }),
        help_text='Título descritivo do chunk'
    )
    
    content = forms.CharField(
        label='Conteúdo',
        required=False,
        widget=CKEditorWidget(attrs={
            'class': 'form-control',
        }),
        help_text='Conteúdo do chunk (pode ser preenchido depois)'
    )
    
    tags = forms.CharField(
        label='Tags',
        required=False,
        max_length=255,
        widget=forms.TextInput(attrs={
            'class': 'form-control',
            'placeholder': 'Tags separadas por vírgula',
        }),
        help_text='Tags para categorização'
    )
    
    area = forms.ChoiceField(
        label='Área',
        required=False,
        widget=forms.Select(attrs={
            'class': 'form-control',
        }),
        help_text='Área específica (opcional)'
    )
    
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        
        # Carregar áreas ativas
        from .models import Area
        areas = Area.objects.filter(active=True).order_by('order', 'name')
        self.fields['area'].choices = [('', '--- Geral (sem área específica) ---')] + [
            (area.id, area.name) for area in areas
        ]
