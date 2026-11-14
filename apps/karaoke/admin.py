from django.http import HttpResponse
from django.db.models import QuerySet
from django.http import HttpRequest
from django.contrib import admin, messages
from django.core.exceptions import ValidationError
from django.utils.html import format_html

from .models import Song, Request, ArchivedRequest, Submission, ArchivedSubmission


class RequestAdmin(admin.ModelAdmin):
    list_display = [
        'title',
        'artist',
        'ultrastar_url',
        'discord_name',
    ]

    actions = [
        'complete',
        'cancel',
        'download_list',
    ]

    search_fields = [
        'artist',
        'title',
    ]

    def ultrastar_url(self, obj: Request) -> str:
        return format_html("<a href='{url}' target=\"_blank\">{url}</a>", url=obj.ultrastar_url)

    def discord_name(self, obj: Request) -> str:
        return obj.requester.discord_username

    @admin.action(description="Complete the request")
    def complete(self, request: HttpRequest, queryset: QuerySet[Request]) -> None:
        for request_obj in queryset:
            try:
                request_obj.complete()
            except ValidationError:
                messages.error(request, "{0} has an invalid AniList link".format(request_obj))

    @admin.action(description="Cancel the request")
    def cancel(self, request: HttpRequest, queryset: QuerySet[Request]) -> None:
        for request_obj in queryset:
            request_obj.remove()

    @admin.action(description="Download list of urls and their requester")
    def download_list(self, request: HttpRequest, queryset: QuerySet[Submission]) -> HttpResponse:

        output = []

        for request_obj in queryset:
            line = request_obj.submission_url
            if request_obj.requester.discord_username != "":
                line += f'  @{request_obj.requester.discord_username}'
            output.append(line)

        response = HttpResponse('\n'.join(output), content_type="text/plain")
        response['Content-Disposition'] = 'attachment; filename="requests.txt"'
        return response

class ArchivedRequestAdmin(admin.ModelAdmin):
    list_display = [
        'ultrastar_url',
        'status',
    ]


class SubmissionAdmin(admin.ModelAdmin):
    list_display = [
        'title',
        'artist',
        'submission_url',
        'discord_name',
    ]

    actions = [
        'complete',
        'cancel',
        'download_list',
    ]

    search_fields = [
        'artist',
        'title',
    ]

    def submission_url(self, obj: Submission) -> str:
        return format_html("<a href='{url}' target=\"_blank\">{url}</a>", url=obj.submission_url)

    def discord_name(self, obj: Submission) -> str:
        return obj.submitter.discord_username

    @admin.action(description="Complete the submission")
    def complete(self, request: HttpRequest, queryset: QuerySet[Submission]) -> None:
        for request_obj in queryset:
            try:
                request_obj.complete()
            except ValidationError:
                messages.error(request, "{0} has an invalid AniList link".format(request_obj))

    @admin.action(description="Cancel the submission")
    def cancel(self, request: HttpRequest, queryset: QuerySet[Submission]) -> None:
        for request_obj in queryset:
            request_obj.remove()

    @admin.action(description="Download list of urls and their submitter")
    def download_list(self, request: HttpRequest, queryset: QuerySet[Submission]) -> HttpResponse:

        output = []

        for request_obj in queryset:
            line = request_obj.submission_url
            if request_obj.submitter.discord_username != "":
                line += f'  @{request_obj.submitter.discord_username}'
            output.append(line)

        response = HttpResponse('\n'.join(output), content_type="text/plain")
        response['Content-Disposition'] = 'attachment; filename="submissions.txt"'
        return response


class ArchivedSubmissionAdmin(admin.ModelAdmin):
    list_display = [
        'submission_url',
        'status',
    ]

class SongAdmin(admin.ModelAdmin):
    list_display = [
        'title',
        'artist',
        'related_series',
    ]

    search_fields = [
        'artist',
        'title',
    ]

    raw_id_fields = ['related_series']


admin.site.register(Song, SongAdmin)
admin.site.register(Request, RequestAdmin)
admin.site.register(ArchivedRequest, ArchivedRequestAdmin)
admin.site.register(Submission, SubmissionAdmin)
admin.site.register(ArchivedSubmission, ArchivedSubmissionAdmin)
