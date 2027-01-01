from django.urls import path

from . import views

urlpatterns = [
    path("admin/productos/", views.ProductosView.as_view(), name="admin-productos"),
    path("admin/productos/<int:pk>/", views.ProductoDetalleView.as_view(), name="admin-producto"),
    path("admin/productos/<int:pk>/orden/", views.OrdenProductoView.as_view(), name="admin-producto-orden"),
    path("admin/productos/<int:pk>/<str:accion>/", views.AccionProductoView.as_view(), name="admin-producto-accion"),
    path("admin/papelera/", views.PapeleraView.as_view(), name="admin-papelera"),
    path("admin/papelera/<int:pk>/", views.EliminarDefinitivoView.as_view(), name="admin-papelera-definitivo"),
    path("admin/precios/sugerir/", views.SugerenciaPrecioView.as_view(), name="admin-precios-sugerir"),
    path("admin/exportar-pdf/", views.ExportarPdfView.as_view(), name="admin-exportar-pdf"),
    path("publico/productos/", views.ProductosPublicadosView.as_view(), name="publico-productos"),
]
