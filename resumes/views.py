from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.urls import reverse
from django.views.decorators.clickjacking import xframe_options_sameorigin
from django.views.decorators.http import require_POST

from profiles.utils import plural

from .forms import TEMPLATE_INFO, ResumeForm
from .models import Resume, ResumeItem
from .services import (
    build_resume_document,
    editor_sections,
    resume_card,
    resume_summary,
    sync_items,
)


def render_paper(resume, print_mode=False):
    # один и тот же лист используется и для предпросмотра, и для PDF
    doc = build_resume_document(resume)
    return render_to_string(
        f'resumes/paper/{resume.template}.html', {'doc': doc, 'print_mode': print_mode}
    )


@login_required
def resume_list(request):
    cards = [resume_card(r) for r in Resume.objects.filter(user=request.user)]
    n = len(cards)
    if n:
        total = cards[0]['total']
        subtitle = (
            f"{n} {plural(n, 'образ', 'образа', 'образов')} "
            f"из {total} {plural(total, 'записи', 'записей', 'записей')} профиля"
        )
    else:
        subtitle = 'Пока нет ни одного резюме — соберите первое справа'
    return render(request, 'resumes/list.html', {
        'cards': cards,
        'subtitle': subtitle,
        'form': ResumeForm(),
        'templates': TEMPLATE_INFO,
        'selected_template': 'classic',
    })


@login_required
def resume_new(request):
    form = ResumeForm(request.POST or None)
    if form.is_valid():
        resume = form.save(commit=False)
        resume.user = request.user
        resume.save()
        sync_items(resume, default_visible=True)    # новое резюме начинается со всех пунктов
        messages.success(request, 'Резюме создано. Скройте лишнее и расставьте пункты по порядку.')
        return redirect('resume_editor', pk=resume.pk)
    return render(request, 'resumes/new.html', {
        'form': form,
        'templates': TEMPLATE_INFO,
        'selected_template': form['template'].value() or 'classic',
    })


@login_required
def resume_editor(request, pk):
    resume = get_object_or_404(Resume, pk=pk, user=request.user)
    sync_items(resume)    # новые записи профиля появляются скрытыми
    summary = resume_summary(resume)
    return render(request, 'resumes/editor.html', {
        'resume': resume,
        'sections': editor_sections(resume),
        'summary': summary,
        'templates': Resume.TEMPLATES,
    })


@login_required
@xframe_options_sameorigin
def resume_preview(request, pk):
    resume = get_object_or_404(Resume, pk=pk, user=request.user)
    return HttpResponse(render_paper(resume, print_mode=bool(request.GET.get('print'))))


@login_required
@require_POST
def item_toggle(request, pk, item_id):
    resume = get_object_or_404(Resume, pk=pk, user=request.user)
    item = get_object_or_404(ResumeItem, pk=item_id, resume=resume)
    item.is_visible = not item.is_visible
    item.save(update_fields=['is_visible'])
    return redirect('resume_editor', pk=resume.pk)


@login_required
@require_POST
def item_move(request, pk, item_id, direction):
    resume = get_object_or_404(Resume, pk=pk, user=request.user)
    item = get_object_or_404(ResumeItem, pk=item_id, resume=resume)
    siblings = list(resume.items.filter(item_type=item.item_type))    # порядок внутри раздела
    i = siblings.index(item)
    j = i - 1 if direction == 'up' else i + 1
    if 0 <= j < len(siblings):
        other = siblings[j]
        item.position, other.position = other.position, item.position
        item.save(update_fields=['position'])
        other.save(update_fields=['position'])
    return redirect('resume_editor', pk=resume.pk)


@login_required
@require_POST
def item_text(request, pk, item_id):
    resume = get_object_or_404(Resume, pk=pk, user=request.user)
    item = get_object_or_404(ResumeItem, pk=item_id, resume=resume)
    if item.item_type in ('experience', 'project'):    # только там, где есть описание
        item.text_override = request.POST.get('text_override', '').strip()
        item.save(update_fields=['text_override'])
    return redirect('resume_editor', pk=resume.pk)


@login_required
@require_POST
def set_template(request, pk):
    resume = get_object_or_404(Resume, pk=pk, user=request.user)
    template = request.POST.get('template')
    if template in dict(Resume.TEMPLATES):
        resume.template = template
        resume.save(update_fields=['template'])
    return redirect('resume_editor', pk=resume.pk)


@login_required
def resume_pdf(request, pk):
    resume = get_object_or_404(Resume, pk=pk, user=request.user)
    try:
        # импорт внутри вью: если библиотека сломана, остальной сайт продолжает работать
        from weasyprint import HTML
    except (ImportError, OSError):
        # запасной вариант из документации: лист в браузере и «Печать → Сохранить как PDF»
        return redirect(f"{reverse('resume_preview', args=[resume.pk])}?print=1")
    pdf = HTML(string=render_paper(resume)).write_pdf()
    response = HttpResponse(pdf, content_type='application/pdf')
    # в имени файла pk, а не название: кириллица в заголовке требует отдельного кодирования
    response['Content-Disposition'] = f'attachment; filename="resume-{resume.pk}.pdf"'
    return response
