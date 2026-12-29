using System;
using System.Collections.Generic;
using System.Globalization;
using System.Text;
using MobaTrainer.Core;
using MobaTrainer.Localization;
using TMPro;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.InputSystem;
using UnityEngine.UI;

namespace MobaTrainer.UI
{
    /// <summary>Drawing side of the settings screen: navigation, sections, rows and search.</summary>
    public partial class SettingsPanel
    {
        private const float RowHeight = 44f;
        private const float LabelWidth = 400f;
        private const float ControlX = 424f;
        private const float Side = 28f;          // space between the edge of the paper and its rows
        private const float OptionSize = 19f;
        private static readonly Color Paper = Palette.Hex(0x4A3F40);
        private static readonly Color Ink = Palette.Hex(0x120709);

        private class SectionView
        {
            public string title;                 // English
            public Category category;
            public RectTransform root;
            public Image paper;
            public TextMeshProUGUI link;
            public float glow;
            public readonly List<(GameObject row, string words)> rows = new List<(GameObject, string)>();
        }

        private readonly List<SectionView> sections = new List<SectionView>();
        private Category current = Category.Game;
        private Category building;
        private SectionView section;             // rows are added to this one
        private SectionView hovered, marked;
        private GameObject nothingFound;
        private string query = string.Empty;
        private bool builtForSearch;
        private float scrollGoal = -1f;

        private bool Searching => query.Length > 0;

        // ------------------------------------------------------------------ screen

        private void Rebuild()
        {
            Clear(content);
            sections.Clear();
            bindingLabels.Clear();
            paintBlinkKey = null;
            section = hovered = marked = null;
            nothingFound = null;
            scrollGoal = -1f;
            builtForSearch = Searching;

            if (Searching)
            {
                nothingFound = Note("Nothing found");
                foreach (Category c in Enum.GetValues(typeof(Category))) BuildCategory(c);
                Filter();
            }
            else BuildCategory(current);

            if (title != null) title.text = Searching ? "Search" : current.ToString();
            BuildNavigation();
            marked = sections.Count > 0 ? sections[0] : null;
            LayoutRebuilder.ForceRebuildLayoutImmediate(content);
            if (scrollRect != null) scrollRect.verticalNormalizedPosition = 1f;
        }

        private void Open(Category category)
        {
            query = string.Empty;
            if (search != null) search.SetTextWithoutNotify(string.Empty);
            current = category;
            Rebuild();
        }

        private void BuildNavigation()
        {
            Clear(navigation);
            foreach (Category c in Enum.GetValues(typeof(Category)))
            {
                Category category = c;
                bool selected = !Searching && c == current;
                Button b = LinkButton(navigation, "Category_" + c, Loc.T(c.ToString()).ToUpper(Loc.Culture), 27f, 50f, 20f,
                    selected ? Ink : Palette.TextMuted, selected ? Ink : Palette.Text, TextWeight.Heading, out _);
                b.onClick.AddListener(() => { if (Searching || current != category) Open(category); });
                if (!selected) continue;

                Image strip = UIFactory.Image(b.transform, "Strip", Palette.Accent, theme.tornStrip);
                UIFactory.Stretch(strip.rectTransform, -6f, -6f, 1f, 1f);
                strip.transform.SetAsFirstSibling();
                foreach (SectionView s in sections)
                {
                    SectionView target = s;
                    Button link = LinkButton(navigation, "Section_" + s.title, Loc.T(s.title), 19f, 32f, 38f, Palette.TextMuted, Palette.Text, TextWeight.Medium, out s.link);
                    link.onClick.AddListener(() => ScrollTo(target));
                }
                UIFactory.Layout(UIFactory.Rect("Gap", navigation), 10f);
            }
        }

        private Button LinkButton(Transform parent, string name, string text, float size, float height, float indent, Color normal, Color hover, TextWeight weight, out TextMeshProUGUI label)
        {
            Image hit = UIFactory.Image(parent, name, Color.clear, null, true);
            UIFactory.Layout(hit, height);
            Button b = Clickable(hit);
            label = UIFactory.Text(theme, hit.transform, "Label", text, size, normal, TextAlignmentOptions.Left, weight);
            UIFactory.Stretch(label.rectTransform, indent, 0f, 0f, 0f);
            UIFactory.FitText(label, 13f);
            hit.gameObject.AddComponent<UIHoverTint>().Add(label, normal, hover, hover);
            return b;
        }

        private static Button Clickable(Image hit)
        {
            var b = hit.gameObject.AddComponent<Button>();
            b.targetGraphic = hit;
            b.transition = Selectable.Transition.None;
            b.navigation = new Navigation { mode = Navigation.Mode.None };
            hit.gameObject.AddComponent<UIButtonSounds>();
            return b;
        }

        private void ScrollTo(SectionView s)
        {
            if (scrollRect == null || s.root == null) return;
            float room = Mathf.Max(0f, content.rect.height - scrollRect.viewport.rect.height);
            float top = -s.root.anchoredPosition.y - s.root.rect.height * (1f - s.root.pivot.y);
            scrollGoal = Mathf.Clamp(top - 10f, 0f, room);
            marked = s;
        }

        private void Update()
        {
            if (rebuildDirty)
            {
                rebuildDirty = false;
                Rebuild();
            }

            float dt = Time.unscaledDeltaTime;
            if (scrollGoal >= 0f)
            {
                Vector2 p = content.anchoredPosition;
                p.y = Mathf.Lerp(p.y, scrollGoal, 1f - Mathf.Exp(-14f * dt));
                bool wheel = Mouse.current != null && Mathf.Abs(Mouse.current.scroll.ReadValue().y) > 0.01f;
                if (Mathf.Abs(p.y - scrollGoal) < 0.5f) p.y = scrollGoal;
                if (wheel || p.y == scrollGoal) scrollGoal = -1f;
                content.anchoredPosition = p;
            }

            if (hovered != null) marked = hovered;
            foreach (SectionView s in sections)
            {
                s.glow = Mathf.MoveTowards(s.glow, s == hovered ? 1f : 0f, dt / 0.16f);
                s.paper.color = Paper.WithAlpha(s.glow * s.glow * (3f - 2f * s.glow) * 0.8f);
                if (s.link == null) continue;
                Color goal = s == marked ? Palette.AccentHover : Palette.TextMuted;
                UIHoverTint tint = s.link.GetComponentInParent<UIHoverTint>();
                if (tint != null && tint.targets.Length > 0 && tint.targets[0].normal != goal)
                {
                    tint.targets[0].normal = goal;
                    tint.targets[0].hover = tint.targets[0].pressed = s == marked ? Palette.AccentHover : Palette.Text;
                    s.link.color = goal;
                }
            }
        }

        private static void Clear(RectTransform parent)
        {
            for (int i = parent.childCount - 1; i >= 0; i--)
            {
                GameObject child = parent.GetChild(i).gameObject;
                child.SetActive(false);   // Destroy only happens at the end of the frame
                Destroy(child);
            }
        }

        // ------------------------------------------------------------------ search

        private void OnSearch(string text)
        {
            query = Fold(text.Trim());
            if (Searching && builtForSearch) Filter();
            else Rebuild();
        }

        private void Filter()
        {
            bool any = false;
            foreach (SectionView s in sections)
            {
                bool all = Matches(s.title) || Matches(s.category.ToString());
                bool some = false;
                foreach ((GameObject row, string words) in s.rows)
                {
                    bool show = all || words.Contains(query);
                    row.SetActive(show);
                    some |= show;
                }
                s.root.gameObject.SetActive(some);
                any |= some;
            }
            if (nothingFound != null) nothingFound.SetActive(!any);
            scrollGoal = -1f;
            if (scrollRect != null) scrollRect.verticalNormalizedPosition = 1f;
        }

        /// <summary>The query against an English UI text and its translation.</summary>
        private bool Matches(string english) => Words(english).Contains(query);

        private static string Words(string english) => Fold(english + "\n" + Loc.T(english));

        /// <summary>Lower case without accents, so "isinlanma" also finds "Işınlanma".</summary>
        private static string Fold(string s)
        {
            var b = new StringBuilder(s.Length);
            foreach (char c in s.Normalize(NormalizationForm.FormD))
            {
                if (CharUnicodeInfo.GetUnicodeCategory(c) == UnicodeCategory.NonSpacingMark) continue;
                b.Append(c == 'ı' ? 'i' : char.ToLowerInvariant(c));
            }
            return b.ToString().Normalize(NormalizationForm.FormC);
        }

        // ------------------------------------------------------------------ sections and rows

        /// <param name="whose">Small grey text behind the title: the champion these settings are for.</param>
        private void Section(string sectionTitle, string whose = null)
        {
            var s = new SectionView { title = sectionTitle, category = building };
            s.root = UIFactory.Rect("Section_" + sectionTitle, content);
            UIFactory.VerticalGroup(s.root, 0f, new RectOffset((int)Side, (int)Side, 14, 22));

            s.paper = UIFactory.Image(s.root, "Paper", Color.clear, theme.tornPanel, true);
            s.paper.type = Image.Type.Sliced;
            s.paper.gameObject.AddComponent<LayoutElement>().ignoreLayout = true;
            UIFactory.Stretch(s.paper.rectTransform);

            string text = Loc.T(sectionTitle);
            if (Searching && s.category.ToString() != sectionTitle) text += $"   <size=62%><color=#6E6E78>{Loc.T(s.category.ToString())}</color></size>";
            if (whose != null) text += $"   <size=62%><color=#6E6E78>{Loc.T(whose)}</color></size>";
            TextMeshProUGUI head = UIFactory.Text(theme, s.root, "Title", text, 28f, Palette.Text, TextAlignmentOptions.Left, TextWeight.Heading);
            UIFactory.Layout(head, 46f);

            var hover = s.root.gameObject.AddComponent<UIHoverNotify>();
            hover.Entered += () => hovered = s;
            hover.Exited += () => { if (hovered == s) hovered = null; };
            sections.Add(s);
            section = s;
        }

        /// <summary>A line of text above the sections.</summary>
        private GameObject Note(string text)
        {
            RectTransform root = UIFactory.Rect("Note", content);
            UIFactory.Layout(root, 40f);
            TextMeshProUGUI t = UIFactory.Text(theme, root, "Text", text, 18f, Palette.TextMuted, TextAlignmentOptions.Left);
            UIFactory.Stretch(t.rectTransform, Side, Side, 0f, 0f);
            return root.gameObject;
        }

        /// <summary>Label on the left, hairline below; returns the area right of the label. The label brightens under the mouse.</summary>
        private RectTransform Row(string label, params string[] alsoFoundBy)
        {
            Image row = UIFactory.Image(section.root, "Row_" + label, Color.clear, null, true);
            UIFactory.Layout(row, RowHeight);

            Image rule = UIFactory.Image(row.transform, "Rule", Palette.Text.WithAlpha(0.07f), theme.white);
            rule.rectTransform.anchorMin = Vector2.zero;
            rule.rectTransform.anchorMax = new Vector2(1f, 0f);
            rule.rectTransform.pivot = new Vector2(0.5f, 0f);
            rule.rectTransform.sizeDelta = new Vector2(0f, 1f);

            TextMeshProUGUI t = UIFactory.Text(theme, row.transform, "Label", Loc.T(label), OptionSize, Palette.Text, TextAlignmentOptions.Left);
            UIFactory.Place(t.rectTransform, UIFactory.TopLeft, UIFactory.TopLeft, Vector2.zero, new Vector2(LabelWidth, RowHeight));
            UIFactory.FitText(t, 13f);
            row.gameObject.AddComponent<UIHoverTint>().Add(t, Palette.Text.WithAlpha(0.72f), Palette.Text, Palette.Text);

            var words = new StringBuilder(Words(label));
            foreach (string w in alsoFoundBy) words.Append('\n').Append(Words(w));
            section.rows.Add((row.gameObject, words.ToString()));

            RectTransform area = UIFactory.Rect("Control", row.transform);
            return UIFactory.Stretch(area, ControlX, 0f, 0f, 0f);
        }

        private void Toggle(string label, bool on, Action<bool> changed)
        {
            UISwitch sw = UIFactory.Switch(theme, Row(label), "Switch", on);
            UIFactory.Place((RectTransform)sw.transform, new Vector2(0f, 0.5f), new Vector2(0f, 0.5f), Vector2.zero, new Vector2(48f, 24f));
            sw.Changed += changed;
        }

        private void Range(string label, float min, float max, float value, Func<float, string> format, Action<float> changed, bool whole = false)
        {
            RectTransform area = Row(label);
            Slider s = UIFactory.Slider(theme, area, "Slider", min, max, value, whole);
            UIFactory.Place((RectTransform)s.transform, new Vector2(0f, 0.5f), new Vector2(0f, 0.5f), Vector2.zero, new Vector2(380f, 28f));
            TextMeshProUGUI t = UIFactory.Text(theme, area, "Value", format(value), OptionSize, Palette.Text, TextAlignmentOptions.Left, TextWeight.Medium);
            UIFactory.Place(t.rectTransform, new Vector2(0f, 0.5f), new Vector2(0f, 0.5f), new Vector2(402f, 0f), new Vector2(120f, RowHeight));
            s.onValueChanged.AddListener(v => { t.text = format(v); changed(v); });
        }

        /// <summary>All options side by side with a dot each, wrapping when they don't fit. Returns a function that marks another option (-1 = none).</summary>
        private Action<int> Choice(string label, string[] options, int selected, Action<int> changed)
        {
            const float dot = 22f, gap = 30f;
            RectTransform area = Row(label, options);
            float width = scrollRect.viewport.rect.width - ControlX - 2f * Side;
            var dots = new Image[options.Length];
            var tints = new UIHoverTint[options.Length];
            float x = 0f;
            int line = 0;

            for (int i = 0; i < options.Length; i++)
            {
                int index = i;
                Image hit = UIFactory.Image(area, "Option_" + i, Color.clear, null, true);
                Button b = Clickable(hit);
                TextMeshProUGUI t = UIFactory.Text(theme, hit.transform, "Label", Loc.T(options[i]), OptionSize, Palette.Text, TextAlignmentOptions.Left, TextWeight.Medium);
                UIFactory.Stretch(t.rectTransform, dot + 10f, 0f, 0f, 0f);
                dots[i] = UIFactory.Image(hit.transform, "Dot", Color.white, theme.dotOff);
                UIFactory.Place(dots[i].rectTransform, new Vector2(0f, 0.5f), new Vector2(0f, 0.5f), Vector2.zero, new Vector2(dot, dot));
                tints[i] = hit.gameObject.AddComponent<UIHoverTint>();
                tints[i].Add(t, Palette.TextMuted, Palette.Text, Palette.Text);
                tints[i].Add(dots[i], Palette.TextFaint, Palette.TextMuted, Palette.TextMuted);

                float w = dot + 12f + Mathf.Ceil(t.GetPreferredValues(t.text).x);
                if (x > 0f && x + w > width) { x = 0f; line++; }
                UIFactory.Place(hit.rectTransform, UIFactory.TopLeft, UIFactory.TopLeft, new Vector2(x, -line * RowHeight), new Vector2(w, RowHeight));
                x += w + gap;
                b.onClick.AddListener(() => { Paint(index); changed(index); });
            }
            UIFactory.Layout(area.parent, RowHeight * (line + 1));

            void Paint(int chosen)
            {
                for (int i = 0; i < options.Length; i++)
                {
                    if (dots[i] == null) continue;
                    bool on = i == chosen;
                    dots[i].sprite = on ? theme.dotOn : theme.dotOff;
                    UIHoverTint.Target text = tints[i].targets[0], mark = tints[i].targets[1];
                    text.normal = on ? Palette.Text : Palette.TextMuted;
                    mark.normal = on ? Palette.Accent : Palette.TextFaint;
                    mark.hover = mark.pressed = on ? Palette.AccentHover : Palette.TextMuted;
                    text.graphic.color = text.normal;
                    mark.graphic.color = mark.normal;
                }
            }
            Paint(selected);
            return Paint;
        }

        private Button KeyCap(string label, string key)
        {
            Button b = UIFactory.Button(theme, Row(label, key), "Bind", key, ButtonStyle.Secondary, new Vector2(210f, 34f), 17f);
            UIFactory.Place((RectTransform)b.transform, new Vector2(0f, 0.5f), new Vector2(0f, 0.5f), Vector2.zero, new Vector2(210f, 34f));
            return b;
        }

        private void ActionRow(string label, Action clicked)
        {
            Button b = UIFactory.Button(theme, Row(label), "Action", label, ButtonStyle.Danger, new Vector2(210f, 34f), 17f);
            UIFactory.Place((RectTransform)b.transform, new Vector2(0f, 0.5f), new Vector2(0f, 0.5f), Vector2.zero, new Vector2(210f, 34f));
            b.onClick.AddListener(() => clicked());
        }
    }
}
