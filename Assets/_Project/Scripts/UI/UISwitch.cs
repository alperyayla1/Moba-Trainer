using System;
using MobaTrainer.Core;
using UnityEngine;
using UnityEngine.UI;

namespace MobaTrainer.UI
{
    /// <summary>On/off switch: dark pill with a knob that slides and turns from a dash into a tick, animated on unscaled time.</summary>
    [RequireComponent(typeof(Button))]
    public class UISwitch : MonoBehaviour
    {
        public Image track;
        public Image knob;
        public Sprite knobOn, knobOff;
        public float travel = 24f;
        public float duration = 0.14f;

        private static readonly Color TrackOff = Palette.Hex(0x1D1719), TrackOn = Palette.Hex(0x57181E);

        public bool IsOn { get; private set; }
        public event Action<bool> Changed;

        private float t;

        private void Awake()
        {
            GetComponent<Button>().onClick.AddListener(() => Set(!IsOn, false, true));
        }

        public void Set(bool on, bool instant, bool notify = false)
        {
            IsOn = on;
            if (instant)
            {
                t = on ? 1f : 0f;
                Apply();
            }
            if (notify) Changed?.Invoke(on);
        }

        private void Update()
        {
            float target = IsOn ? 1f : 0f;
            if (Mathf.Approximately(t, target)) return;
            t = Mathf.MoveTowards(t, target, Time.unscaledDeltaTime / Mathf.Max(0.01f, duration));
            Apply();
        }

        private void Apply()
        {
            float e = t * t * (3f - 2f * t);
            if (knob != null)
            {
                knob.rectTransform.anchoredPosition = new Vector2(Mathf.Lerp(-travel * 0.5f, travel * 0.5f, e), 0f);
                Sprite face = e >= 0.5f ? knobOn : knobOff;
                if (face != null) knob.sprite = face;
                knob.color = Color.Lerp(Palette.TextMuted, Palette.Accent, e);
            }
            if (track != null) track.color = Color.Lerp(TrackOff, TrackOn, e);
        }
    }
}
