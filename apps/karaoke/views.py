from django.http import HttpRequest, HttpResponse
from django.shortcuts import render
from django.db.models import Q
from django.core.paginator import Paginator, InvalidPage
from django.contrib import messages
from django.contrib.auth.decorators import login_required

from .models import Song, Submission, Request
from .forms import KaraokeRequestForm, KaraokeSubmissionForm


def karaoke_list(request: HttpRequest, page: int) -> HttpResponse:
    query = request.GET.get('query')
    try:
        sort = request.GET.get('query_sort', 'title')
    except (ValueError, TypeError):
        sort = 'title'

    # Map sort to fields, raw sort value is not used to prevent users from entering their own fields to sort by.
    if sort == 'artist':
        mapped_sort = 'artist'
    elif sort == 'date':
        mapped_sort = '-id'
    else:
        mapped_sort = 'title'

    if query:
        songs_list = Song.objects.filter(
            Q(title__icontains=query) | Q(artist__icontains=query) | Q(related_series__title_english__icontains=query)
            | Q(related_series__title_romaji__icontains=query)
        ).distinct().order_by(mapped_sort)
    else:
        songs_list = Song.objects.filter().distinct().order_by(mapped_sort)

    paginator = Paginator(songs_list, 24)

    try:
        context_songs_page = paginator.page(page)
    except InvalidPage:
        context_songs_page = paginator.page(1)

    context = {
        'query': query,
        'query_sort': sort,
        'songs_page': context_songs_page
    }

    return render(request, 'karaoke/list.html', context=context)

@login_required
def submit_song(request: HttpRequest) -> HttpResponse:

    submissions_list = Submission.objects.filter().distinct().order_by('id')
    context = {'submissions': submissions_list}

    if request.method == 'POST':
        form = KaraokeSubmissionForm(request.POST)
        if request.user.is_authenticated:
            pending_submissions = len(submissions_list.filter(submitter=request.user.member))
            SUBMISSION_LIMIT = 1000
            if pending_submissions < SUBMISSION_LIMIT and form.is_valid():
                form.submit(request.user.member)
                messages.add_message(request, messages.SUCCESS, 'Your request has been submitted!')
            elif not form.is_valid():
                form_errors = form.non_field_errors()
                if form_errors:
                    # Either the request is a duplicate or the song is already in the list
                    for error in form_errors:
                        messages.add_message(request, messages.ERROR, str(error))
                else:
                    messages.add_message(request, messages.ERROR, 'Please correct the errors below')
                context['form'] = form
            else:
                messages.add_message(request, messages.ERROR, 'You have too many pending requests.')
        else:
            messages.add_message(request, messages.ERROR, 'You need to login to request songs.')
    return render(request, 'karaoke/submission.html', context=context)

@login_required
def request_song(request: HttpRequest) -> HttpResponse:

    requests_list = Request.objects.filter().distinct().order_by('id')
    context = {'requests': requests_list}

    if request.method == 'POST':
        form = KaraokeRequestForm(request.POST)
        if request.user.is_authenticated:
            pending_requests = len(requests_list.filter(requester=request.user.member))
            REQUEST_LIMIT = 10
            if pending_requests < REQUEST_LIMIT and form.is_valid():
                form.submit(request.user.member)
                messages.add_message(request, messages.SUCCESS, 'Your request has been submitted!')
            elif not form.is_valid():
                form_errors = form.non_field_errors()
                if form_errors:
                    # Either the request is a duplicate or the song is already in the list
                    for error in form_errors:
                        messages.add_message(request, messages.ERROR, str(error))
                else:
                    messages.add_message(request, messages.ERROR, 'Please correct the errors below')
                context['form'] = form
            else:
                messages.add_message(request, messages.ERROR, 'You have too many pending requests.')
        else:
            messages.add_message(request, messages.ERROR, 'You need to login to request songs.')
    return render(request, 'karaoke/request.html', context=context)

def mapping_guide3(request: HttpRequest) -> HttpResponse:
    return render(request, 'karaoke/guide3.html')

def mapping_guide2(request: HttpRequest) -> HttpResponse:
    return render(request, 'karaoke/guide2.html')
