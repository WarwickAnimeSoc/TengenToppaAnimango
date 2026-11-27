from apps.members.models import SUMembershipLog
import logging
import httpx2
from smtplib import SMTPAuthenticationError

from xml.etree.ElementTree import Element, fromstring

from django.core.management.base import BaseCommand
from django.conf import settings
from django.template.defaultfilters import title
from django.contrib.auth.models import User
from django.utils.crypto import get_random_string
from django.core.mail import send_mail


class SUMember:
    warwick_id: str
    first_name: str
    last_name: str
    email: str

    def __init__(self, xml_member: Element):
        warwick_id = xml_member.find('UniqueID')
        first_name = xml_member.find('FirstName')
        last_name = xml_member.find('LastName')
        email = xml_member.find('EmailAddress')

        # IDK what the previous version was trying to do, because it would just silently fails.
        # TODO: check SU API to see if such case would actually happen
        if warwick_id is None or warwick_id.text is None:
            raise ValueError("A non-student has joined the society")


        if ((warwick_id is None or warwick_id.text is None) or
            (first_name is None or first_name.text is None) or 
            (last_name is None or last_name.text is None) or
            (email is None or email.text is None)):
            raise ValueError("Required fields not found. SU API may have changed.")

        # Student ID validation
        if len(warwick_id.text) != 7:
            raise ValueError(f'Warwick IDs should be a 7 digit integer! {warwick_id} is not valid')

        try:
            int(warwick_id.text)
        except ValueError:
            raise ValueError(f'Warwick IDs should be a 7 digit integer! {warwick_id} is not valid')

        self.warwick_id = warwick_id.text
        self.first_name = title(first_name.text)
        self.last_name = title(last_name.text)
        self.email = email.text


def get_members() -> list[SUMember]:
    # Get#'s a list of all the current members from the SU API.
    try:
        # SU returns redirect
        request = httpx2.get('https://www.warwicksu.com/membershipapi/listmembers/' + settings.SU_API_KEY, follow_redirects=True)
    except Exception as e:
        raise e

    # API response is in xml.
    xml_tree = fromstring(request.text.encode('utf-8'))
    members = []
    for xml_member in xml_tree:
        members.append(SUMember(xml_member))

    return members


def sync_with_database(members_list: list[SUMember], logger: logging.Logger) -> tuple[int, int, int]:
    """
    returns number of new members
    """

    # remove all members that did not renew/drop membership from su log,
    # but once a member always a member in the main database.
    members_id_list = list(map(lambda m: m.warwick_id, members_list))
    purge_su_log = SUMembershipLog.objects.exclude(warwick_id__in=members_id_list)
    purge_su_log_count = purge_su_log.count()
    purge_su_log.delete()

    new_su_log_count = 0
    new_member_count = 0
    for member in members_list:
        su_log, new_register = SUMembershipLog.objects.get_or_create(
            warwick_id=member.warwick_id,
        )

        if not new_register and su_log.user is not None:
            # already known in SUMembershipLog
            continue

        user = User.objects.filter(username=member.warwick_id).first()
        if new_register and user is not None:
            # previously a member, currently renewing,
            # only need to save log.
            su_log.user = user
            su_log.save()
            new_su_log_count += 1
            continue

        # if you reach here, there is no record of user in the database
        # may be a first encounter in su log,
        # or su logged but user creation failed.
        user = register_new_member(member, logger)
        su_log.user = user
        su_log.save() 
        if new_register:
            new_su_log_count += 1
        new_member_count += 1

    return (new_member_count, new_su_log_count, purge_su_log_count)
            

def register_new_member(member: SUMember, logger: logging.Logger) -> User:
    temporary_password = get_random_string(12)

    # Try to create the new User object.
    try:
        user = User.objects.create_user(
            username=member.warwick_id,
            password=temporary_password,
            email=member.email,
            first_name=member.first_name,
            last_name=member.last_name
        )
        user.save()
    except Exception as e:
        raise e

    # Try to send an email to the new user containing their temporary password.
    try:
        send_signup_mail(user, temporary_password)
    except SMTPAuthenticationError:
        # Delete the user if the email fails to send
        user.delete()

        error_string = 'There was an error connecting to the society gmail. Check the less secure devices setting' \
                       ' in gmail.'
        raise PermissionError(error_string)
    except Exception as e:
        # Delete the user if the email fails to send
        user.delete()
        raise e

    # If no errors then log the user as created
    logger.info(f'Created user: {member.first_name} {member.last_name} ({member.warwick_id}) | Welcome email has been sent to {member.email}')
    return user


def send_signup_mail(user: User, password: str) -> None:
    subject = 'Welcome to the University of Warwick Anime and Manga Society'
    message = 'Hi,\n\n' \
              'Welcome to the University of Warwick Anime and Manga Society! Your login details are as follows:\n\n' \
              'Username: {username}\n' \
              'Password: {password}\n\n' \
              'You can log in at https://animesoc.co.uk/members/login/. We suggest you change your \n' \
              'password as soon as you log in. Do that by clicking on your temporary nickname (top right corner)\n' \
              'and then selecting profile. Don\'t forget to change your nickname, too!\n\n' \
              'Regards,\n' \
              'Warwick Anime and Manga Society\n\n'.format(username=user.username, password=password)
    send_mail(subject, message, settings.DEFAULT_FROM_EMAIL, [user.email], fail_silently=False)


class Command(BaseCommand):
    help = 'Gets a list of all current members from the SU and creates accounts for them'

    def handle(self, *args, **options):
        logger = logging.getLogger('user_creator_logger')

        try:
            members_list = get_members()
            counts = sync_with_database(members_list, logger)
            logger.info(
                    f'Synced SU members: (total: {len(members_list)}, new: {counts[1]}, purged: {counts[2]}) | New accounts: {counts[0]}'
            )

            print(f'Synced SU members: (total: {len(members_list)}, new: {counts[1]}, purged: {counts[2]}) | New accounts: {counts[0]}') # For discord bot
        except Exception as e:
            print(f'[ERROR] {e}')   # For discord bot
            logger.exception(e)
