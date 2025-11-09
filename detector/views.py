import os
from django.shortcuts import render, redirect, get_object_or_404
from django.urls import reverse
from django.http import HttpResponseForbidden
from .forms import UploadForm
from .models import UploadedFile

# Try to import the real checker. If it fails (syntax error / missing deps),
# provide a safe fallback so the site can start while you debug the checker.
try:
    from .plagiarism_checker import check_similarity  # your real function
except Exception as e:
    # fallback: simple stub that returns 0.0 (or None) and logs the import error to console
    print("Warning: failed to import plagiarism_checker.check_similarity:", e)
    def check_similarity(a, b):
        # a, b are file paths — this stub returns 0.0 so UI still works.
        # Change it later to call your real algorithm.
        return 0.0


def upload_file(request):
    """
    Handles GET: show upload form and recent files.
    Handles POST: save uploaded file, compare with last upload (if any), show result.
    """
    files = UploadedFile.objects.order_by('-uploaded_at')
    if request.method == 'POST':
        form = UploadForm(request.POST, request.FILES)
        if form.is_valid():
            instance = form.save()  # saves file record and the file to MEDIA_ROOT/uploads/

            # find most recent previous file (exclude current)
            previous = (
                UploadedFile.objects.exclude(id=instance.id).order_by('-uploaded_at').first()
            )
            similarity = None
            if previous:
                try:
                    # compute similarity using file paths
                    similarity = check_similarity(instance.file.path, previous.file.path)
                except Exception as e:
                    # if checker fails, keep similarity None (you can log e)
                    print("check_similarity error:", e)
                    similarity = None

                # ensure numeric type for template comparisons
                if similarity is not None:
                    try:
                        similarity = float(similarity)
                    except Exception:
                        similarity = None

                    # save similarity on the instance record (optional)
                    if similarity is not None:
                        instance.result = similarity
                        instance.save()

            # render result page (you could redirect to a result view instead)
            return render(request, 'detector/result.html', {'similarity': similarity})
    else:
        form = UploadForm()
    return render(request, 'detector/upload.html', {'form': form, 'files': files})


def history_view(request):
    """Show all uploaded files (most recent first)."""
    files = UploadedFile.objects.order_by('-uploaded_at')
    return render(request, 'detector/history.html', {'files': files})


def delete_file(request, pk):
    """Delete file entry and its file from storage. Only allow POST for safety."""
    if request.method != 'POST':
        return HttpResponseForbidden("Only POST allowed")
    obj = get_object_or_404(UploadedFile, pk=pk)
    # delete file from filesystem/storage first
    try:
        obj.file.delete(save=False)
    except Exception:
        pass
    obj.delete()
    return redirect(reverse('history'))
