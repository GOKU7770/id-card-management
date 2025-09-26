from django.urls import path
from django.conf import settings
from .views import home, id_card_view, generate_vertical_id_card_pdf,generate_and_email_id_card_pdf
from django.conf.urls.static import static
from django.contrib.auth.decorators import login_required
from django.views.static import serve

urlpatterns = [
    path('', home, name='home'),
    path('idcard/<str:emp_id>/', id_card_view, name='id_card_view'),
    path('idcard/pdf/vertical/<str:emp_id>/', generate_vertical_id_card_pdf, name='vertical_id_card_pdf'),
    path('idcard/email/<str:emp_id>/', generate_and_email_id_card_pdf, name='email_id_card_pdf'),


] 

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)




@login_required
def protected_media(request, path):
    return serve(request, path, document_root=settings.MEDIA_ROOT)

urlpatterns += [
    path('media/<path:path>', protected_media, name='protected_media'),
]