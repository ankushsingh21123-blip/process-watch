import json
import math
from django.http import JsonResponse, HttpResponseBadRequest
from django.shortcuts import render, get_object_or_404
from django.views.decorators.csrf import csrf_exempt
from .models import Machine
from . import detect

SAMPLE = [0.42,0.45,0.44,0.46,0.43,0.47,0.45,0.48,0.46,0.49,0.52,0.55,0.61,0.72,0.95,1.35]

def parse_reading(raw):
    if isinstance(raw, bool):
        raise ValueError
    number = float(raw)
    if not math.isfinite(number) or abs(number) > 1e150:
        raise ValueError
    return number


def health(request):
    return JsonResponse({"status": "ok", "service": "process-watch"})

@csrf_exempt
def machines(request):
    if request.method == "GET":
        data = [{"id": m.id, "name": m.name, "sensor": m.sensor, "n_readings": len(m.values())}
                for m in Machine.objects.order_by("-id")]
        return JsonResponse({"machines": data})
    if request.method == "POST":
        try:
            body = json.loads(request.body or "{}")
        except (ValueError, UnicodeDecodeError):
            return HttpResponseBadRequest("invalid JSON")
        if not isinstance(body, dict):
            return HttpResponseBadRequest("expected a JSON object")
        if not all(isinstance(body.get(k, ""), str) for k in ("name", "sensor")):
            return HttpResponseBadRequest("name and sensor must be text")
        name = (body.get("name") or "").strip() or "Unnamed machine"
        sensor = (body.get("sensor") or "vibration").strip()
        readings = body.get("readings")
        if readings is None:
            readings = SAMPLE if body.get("sample") else []
        try:
            if not isinstance(readings, list):
                raise ValueError
            readings = [parse_reading(v) for v in readings]
        except (TypeError, ValueError, OverflowError):
            return HttpResponseBadRequest("readings must be a list of numbers")
        m = Machine.objects.create(name=name, sensor=sensor, readings=json.dumps(readings))
        return JsonResponse({"id": m.id, "name": m.name, "sensor": m.sensor, "n_readings": len(readings)}, status=201)
    return HttpResponseBadRequest("method not allowed")

def machine_detail(request, pk):
    m = get_object_or_404(Machine, pk=pk)
    return JsonResponse({"id": m.id, "name": m.name, "sensor": m.sensor, "readings": m.values()})

@csrf_exempt
def add_reading(request, pk):
    if request.method != "POST":
        return HttpResponseBadRequest("method not allowed")
    m = get_object_or_404(Machine, pk=pk)
    try:
        body = json.loads(request.body or "{}")
        if not isinstance(body, dict):
            raise ValueError
        value = parse_reading(body.get("value"))
    except (TypeError, ValueError, OverflowError):
        return HttpResponseBadRequest("numeric value required")
    values = m.values()
    values.append(value)
    updated = Machine.objects.filter(pk=m.pk, readings=m.readings).update(readings=json.dumps(values))
    if not updated:
        return JsonResponse({"error": "Readings changed. Refresh and retry."}, status=409)
    flags = detect.detect_anomalies(values)
    return JsonResponse({"id": m.id, "n_readings": len(values),
                         "anomalous_now": any(f["index"] == len(values) - 1 for f in flags)})

def analyze_view(request, pk):
    m = get_object_or_404(Machine, pk=pk)
    values = m.values()
    if len(values) < 2:
        return HttpResponseBadRequest("at least two readings required")
    try:
        threshold = float(request.GET.get("threshold", 2.5))
    except ValueError:
        return HttpResponseBadRequest("threshold must be numeric")
    if not math.isfinite(threshold) or threshold <= 0:
        return HttpResponseBadRequest("threshold must be positive and finite")
    return JsonResponse({
        "machine": m.name, "sensor": m.sensor, "n_readings": len(values),
        "rolling_mean_5": detect.rolling_mean(values, 5),
        "anomalies": detect.detect_anomalies(values, threshold),
        "health_score": detect.health_score(values, threshold),
    })

def forecast_view(request, pk):
    m = get_object_or_404(Machine, pk=pk)
    values = m.values()
    try:
        steps = int(request.GET.get("steps", 5))
    except ValueError:
        return HttpResponseBadRequest("steps must be an integer")
    res = detect.trend_forecast(values, steps)
    if res is None:
        return HttpResponseBadRequest("not enough readings")
    return JsonResponse({"machine": m.name, "sensor": m.sensor, **res})

def dashboard(request):
    return render(request, "dashboard.html")
