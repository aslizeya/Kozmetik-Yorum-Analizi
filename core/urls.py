from django.contrib import admin
from django.urls import path
from products.views import dashboard  # dashboard fonksiyonunu içe aktardığından emin ol

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', dashboard, name='dashboard'), # Anasayfayı dashboard'a bağladık
]