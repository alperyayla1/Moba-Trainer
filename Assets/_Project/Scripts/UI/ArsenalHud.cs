using MobaTrainer.Core;
using MobaTrainer.Gameplay;
using TMPro;
using UnityEngine;
using UnityEngine.UI;
using D = MobaTrainer.Gameplay.ArsenalData;

namespace MobaTrainer.UI
{
    /// <summary>
    /// The Armorer's weapon panel, left of the ability bar: main weapon and off-hand with their charges and
    /// Q cooldowns, the three weapons on the rack in order, held discs, and the name of a finished combo.
    /// Hidden for the other heroes. Text only changes when a value does.
    /// </summary>
    public class ArsenalHud : MonoBehaviour
    {
        private ArsenalKit kit;
        private GameObject panel;
        private readonly Hand[] hands = new Hand[2];
        private readonly Image[] rack = new Image[D.Count - 2];
        private TextMeshProUGUI discs, combo;
        private int shownDiscs = -1;
        private float comboTimer, rackPulse;

        private class Hand
        {
            public Image chip, cooldown;
            public TextMeshProUGUI charge, name;
            public int shown = -1;
        }

        public static void Create(UITheme theme, Transform hud, ArsenalKit kit)
        {
            if (kit == null) return;
            RectTransform rt = UIFactory.Rect("ArsenalHud", hud);
            UIFactory.Stretch(rt);
            var view = rt.gameObject.AddComponent<ArsenalHud>();
            view.kit = kit;
            view.Build(theme, rt);
        }

        private void Build(UITheme theme, Transform root)
        {
            Image plate = UIFactory.Rounded(theme, root, "Weapons", Palette.BgElevated.WithAlpha(0.9f), theme.radiusPanel);
            UIFactory.Place(plate.rectTransform, UIFactory.BottomCenter, UIFactory.BottomRight, new Vector2(-216f, 28f), new Vector2(286f, 80f));
            UIFactory.Outline(theme, plate.transform, Palette.Border, theme.radiusPanel);
            panel = plate.gameObject;
            hands[0] = BuildHand(theme, plate.transform, "Main", 10f, 92f, theme.sizeTitle);
            hands[1] = BuildHand(theme, plate.transform, "OffHand", 110f, 74f, theme.sizeSmall);
            for (int i = 0; i < rack.Length; i++)
            {
                rack[i] = UIFactory.Rounded(theme, plate.transform, "Rack" + i, Color.white, theme.radiusSmall);
                float size = i == 0 ? 24f : 18f;                    // the next weapon is the big one
                UIFactory.Place(rack[i].rectTransform, UIFactory.BottomLeft, UIFactory.Center, new Vector2(208f + i * 26f, 40f), new Vector2(size, size));
            }
            discs = Label(theme, root, "Discs", theme.sizeBody, new Vector2(0f, 156f), D.Colors[(int)ArsenalWeapon.Halo]);
            combo = Label(theme, root, "Combo", theme.sizeHeading, new Vector2(0f, 196f), Palette.Highlight);

            kit.HandsChanged += Refresh;
            kit.NextShown += () => rackPulse = 0.5f;
            kit.ComboLanded += name => { combo.text = name.ToUpperInvariant(); comboTimer = 1.6f; };
            Refresh();
        }

        private static TextMeshProUGUI Label(UITheme theme, Transform root, string name, float size, Vector2 at, Color color)
        {
            TextMeshProUGUI t = UIFactory.Text(theme, root, name, "", size, color, TextAlignmentOptions.Center, TextWeight.Heading);
            UIFactory.Place(t.rectTransform, UIFactory.BottomCenter, UIFactory.BottomCenter, at, new Vector2(600f, 34f));
            Localization.Localizer.Exclude(t);
            return t;
        }

        private static Hand BuildHand(UITheme theme, Transform parent, string id, float x, float width, float numberSize)
        {
            var h = new Hand();
            h.chip = UIFactory.Rounded(theme, parent, id, Color.white, theme.radiusButton);
            UIFactory.Place(h.chip.rectTransform, UIFactory.BottomLeft, UIFactory.BottomLeft, new Vector2(x, 10f), new Vector2(width, 60f));
            h.charge = UIFactory.Text(theme, h.chip.transform, "Charge", "", numberSize, Palette.Text, TextAlignmentOptions.Center, TextWeight.Heading);
            UIFactory.Stretch(h.charge.rectTransform, 0f, 0f, 2f, 18f);
            h.name = UIFactory.Text(theme, h.chip.transform, "Name", "", 13f, Palette.Text, TextAlignmentOptions.Center, TextWeight.Semibold);
            UIFactory.Stretch(h.name.rectTransform, 0f, 0f, 38f, 4f);
            h.cooldown = UIFactory.Image(h.chip.transform, "Cooldown", Palette.Text.WithAlpha(0.85f), theme.white);
            UIFactory.Place(h.cooldown.rectTransform, UIFactory.BottomLeft, UIFactory.BottomLeft, Vector2.zero, new Vector2(0f, 3f));
            Localization.Localizer.Exclude(h.charge);
            Localization.Localizer.Exclude(h.name);
            return h;
        }

        private void OnDestroy()
        {
            if (kit != null) kit.HandsChanged -= Refresh;
        }

        private void Refresh()
        {
            Paint(hands[0], kit.Main, 0.55f);
            Paint(hands[1], kit.Off, 0.30f);
            for (int i = 0; i < rack.Length; i++) rack[i].color = D.Colors[(int)kit.Rack(i)].WithAlpha(i == 0 ? 0.95f : 0.45f);
        }

        private static void Paint(Hand h, ArsenalWeapon w, float strength)
        {
            h.chip.color = Color.Lerp(Palette.Surface, D.Colors[(int)w], strength);
            h.name.text = D.Names[(int)w];
            h.shown = -1;
        }

        private void Update()
        {
            if (panel.activeSelf != kit.Active) panel.SetActive(kit.Active);
            if (!kit.Active) { discs.text = combo.text = string.Empty; shownDiscs = -1; return; }

            Tick(hands[0], kit.Main);
            Tick(hands[1], kit.Off);

            if (kit.Discs != shownDiscs)
            {
                shownDiscs = kit.Discs;
                if (shownDiscs > 0) discs.SetText("+{0} discs", shownDiscs); else discs.text = string.Empty;
            }
            discs.alpha = 0.35f + 0.65f * kit.DiscTime01;

            if (comboTimer > 0f)
            {
                comboTimer -= Time.unscaledDeltaTime;
                combo.alpha = Mathf.Clamp01(comboTimer / 0.4f);
                if (comboTimer <= 0f) combo.text = string.Empty;
            }
            rackPulse = Mathf.Max(0f, rackPulse - Time.unscaledDeltaTime);
            rack[0].rectTransform.localScale = Vector3.one * (1f + Mathf.Sin(rackPulse / 0.5f * Mathf.PI) * 0.6f);
        }

        private void Tick(Hand h, ArsenalWeapon w)
        {
            int c = kit.Charge(w);
            if (c != h.shown)
            {
                h.shown = c;
                h.charge.SetText("{0}", c);
                h.charge.color = c <= D.LowCharge ? Palette.Danger : Palette.Text;
            }
            float cd = kit.SkillCooldown(w), total = kit.weaponSkills[(int)w].cooldown;
            h.cooldown.rectTransform.sizeDelta = new Vector2(h.chip.rectTransform.sizeDelta.x * Mathf.Clamp01(cd / Mathf.Max(0.01f, total)), 3f);
        }
    }
}
