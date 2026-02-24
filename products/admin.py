from django.contrib import admin
from .models import Product, Review

admin.site.register(Product)

class ReviewAdmin(admin.ModelAdmin):
    list_display = ('text_kisalt', 'sentiment', 'confidence', 'star_given', 'created_at')
    list_filter = ('sentiment', 'star_given', 'product')
    search_fields = ('text',)

    def text_kisalt(self, obj):
        return obj.text[:50] + "..." if len(obj.text) > 50 else obj.text
    text_kisalt.short_description = "Yorum İçeriği"

admin.site.register(Review, ReviewAdmin)