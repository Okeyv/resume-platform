from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from profiles.utils import plural

from .forms import TEMPLATE_INFO, ResumeForm
from .models import Resume, ResumeItem
from .services import editor_sections, resume_card, resume_summary, sync_items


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
