from django.shortcuts import render, redirect, get_object_or_404
from django.db import models
from django.contrib.auth import login, logout
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

from django.views.decorators.http import require_POST
from django.utils import timezone
from .models import Task
@login_required
@require_POST
def user_logout(request):
    logout(request)
    return redirect('login')


@login_required
def task_list(request):

    # ADD NEW TASK
    if request.method == 'POST':

        title = request.POST.get('title')
        description = request.POST.get('description')
        due_date = request.POST.get('due_date')
        priority = request.POST.get('priority')
        category = request.POST.get('category')

        if title:
            Task.objects.create(
                user=request.user,
                title=title,
                description=description,
                due_date=due_date or None,
                priority=priority,
                category=category
            )

        return redirect('task_list')

    # DISPLAY LOGGED-IN USER'S TASKS
    tasks = Task.objects.filter(
        user=request.user
    ).order_by('-id')

    # SEARCH FILTER
    search = request.GET.get('search', '')

    if search:
        tasks = tasks.filter(title__icontains=search)

    # PRIORITY FILTER
    priority = request.GET.get('priority', '')

    if priority in ['High', 'Medium', 'Low']:
        tasks = tasks.filter(priority=priority)

    # CATEGORY FILTER
    category = request.GET.get('category', '')

    if category in ['Study', 'Work', 'Personal', 'Health', 'Other']:
        tasks = tasks.filter(category=category)

    # STATUS FILTER
    status = request.GET.get('status', '')

    if status == 'completed':
        tasks = tasks.filter(completed=True)

    elif status == 'pending':
        tasks = tasks.filter(completed=False)

    # SORT TASKS
    sort = request.GET.get('sort', '')

    if sort == 'oldest':
        tasks = tasks.order_by('id')

    elif sort == 'due_soon':
        tasks = tasks.order_by('due_date', 'id')

    elif sort == 'due_later':
        tasks = tasks.order_by('-due_date', '-id')

    elif sort == 'priority':
        tasks = tasks.order_by(
            models.Case(
                models.When(priority='High', then=0),
                models.When(priority='Medium', then=1),
                models.When(priority='Low', then=2),
                output_field=models.IntegerField()
            ),
            'due_date'
        )

    # USER-SPECIFIC STATISTICS
    user_tasks = Task.objects.filter(user=request.user)

    total_tasks = user_tasks.count()
    completed_tasks = user_tasks.filter(completed=True).count()
    pending_tasks = user_tasks.filter(completed=False).count()
    
    today = timezone.localdate()

    today_tasks = user_tasks.filter(
        due_date=today,
        completed=False
    ).count()

    upcoming_tasks = user_tasks.filter(
        due_date__gt=today,
        completed=False
    ).count()

    overdue_tasks = user_tasks.filter(
        due_date__lt=today,
        completed=False
    ).count()

    return render(request, 'tasks/task_list.html', {
    'tasks': tasks,
    'search': search,
    'selected_priority': priority,
    'selected_category': category,
    'selected_status': status,
    'selected_sort': sort,

    'total_tasks': total_tasks,
    'completed_tasks': completed_tasks,
    'pending_tasks': pending_tasks,

    'today_tasks': today_tasks,
    'upcoming_tasks': upcoming_tasks,
    'overdue_tasks': overdue_tasks,
})


# DELETE TASK
@login_required
@require_POST
def delete_task(request, task_id):

    task = get_object_or_404(
        Task,
        id=task_id,
        user=request.user
    )

    task.delete()

    return redirect('task_list')

# COMPLETE OR UNDO TASK
@login_required
@require_POST
def complete_task(request, task_id):

    task = get_object_or_404(
        Task,
        id=task_id,
        user=request.user
    )

    task.completed = not task.completed
    task.save(update_fields=['completed'])

    return redirect('task_list')


# EDIT TASK
@login_required
def edit_task(request, task_id):

    task = get_object_or_404(
        Task,
        id=task_id,
        user=request.user
    )

    if request.method == 'POST':

        task.title = request.POST.get('title')
        task.description = request.POST.get('description')
        task.due_date = request.POST.get('due_date') or None
        task.priority = request.POST.get('priority')
        task.category = request.POST.get('category')

        task.save()

        return redirect('task_list')

    return render(request, 'tasks/edit_task.html', {
        'task': task
    })

def register(request):

    if request.method == 'POST':

        form = UserCreationForm(request.POST)

        if form.is_valid():

            user = form.save()
            login(request, user)

            return redirect('task_list')

    else:
        form = UserCreationForm()

    return render(request, 'tasks/register.html', {
        'form': form
    })
def user_login(request):

    if request.method == 'POST':

        form = AuthenticationForm(
            request,
            data=request.POST
        )

        if form.is_valid():

            user = form.get_user()
            login(request, user)

            return redirect('task_list')

    else:
        form = AuthenticationForm()

    return render(request, 'tasks/login.html', {
        'form': form
    })