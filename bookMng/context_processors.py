from .models import MainMenu


def navigation_menu(request):
    return {
        'item_list': MainMenu.objects.all()
    }
