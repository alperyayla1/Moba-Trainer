using System.Collections.Generic;
using System.Text;
using MobaTrainer.Core;
using MobaTrainer.ExtremeSurvivor;
using MobaTrainer.Flow;
using MobaTrainer.Gameplay;
using MobaTrainer.Input;
using MobaTrainer.UI;
using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace MobaTrainer.RiftSurvivor
{
    /// <summary>Independent augment/item cards, hover details, XP bar, build list and extra actives.</summary>
    public sealed class RiftUI : MonoBehaviour
    {
        private RiftSurvivorScenario scenario;
        private PlayerController player;
        private SurvivorItemSystem items;
        private RiftProgression progress;
        private RiftAugmentRuntime runtime;
        private Dictionary<SurvivorItem, RiftRarity> rarities;
        private GameFlowController flow;
        private UITheme theme;
        private RectTransform hud, modal, cards;
        private Image xpFill, tooltip;
        private TextMeshProUGUI xpLabel, timerLabel, title, buildLabel, tooltipText;
        private Button reroll;
        private readonly Button[] inventory = new Button[4], activeButtons = new Button[2];
        private readonly Image[] inventoryFrames = new Image[4];
        private readonly string[] activeNames = { "Sunbreak", "Homeward" };
        public bool OfferOpen { get; private set; }
        public bool ItemOffer { get; private set; }

        public static RiftUI Create(RiftSurvivorScenario scenario, PlayerController player, SurvivorItemSystem items,
            RiftProgression progress, RiftAugmentRuntime runtime, Dictionary<SurvivorItem, RiftRarity> rarities)
        {
            var go = new GameObject("StarfallCircuitUI", typeof(RectTransform));
            var ui = go.AddComponent<RiftUI>();
            ui.scenario = scenario; ui.player = player; ui.items = items; ui.progress = progress;
            ui.runtime = runtime; ui.rarities = rarities; ui.Build();
            return ui;
        }

        private TextMeshProUGUI Text(Transform parent, string name, string text, float size, Vector2 position, Vector2 dimensions)
        {
            var label = UIFactory.Text(theme, parent, name, text, size, Palette.Text, TextAlignmentOptions.Center, TextWeight.Medium);
            UIFactory.Place(label.rectTransform, UIFactory.Center, UIFactory.Center, position, dimensions);
            label.textWrappingMode = TextWrappingModes.Normal;
            return label;
        }

        private void Build()
        {
            var sharedHud = FindAnyObjectByType<HUDController>(FindObjectsInactive.Include);
            theme = sharedHud != null ? sharedHud.theme : null;
            flow = FindAnyObjectByType<GameFlowController>(FindObjectsInactive.Include);
            gameObject.layer = LayerMask.NameToLayer("UI");
            var canvas = gameObject.AddComponent<Canvas>();
            canvas.renderMode = RenderMode.ScreenSpaceOverlay; canvas.sortingOrder = 5;
            var scaler = gameObject.AddComponent<CanvasScaler>();
            scaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
            scaler.referenceResolution = new Vector2(1920f, 1080f); scaler.matchWidthOrHeight = 0.5f;
            gameObject.AddComponent<GraphicRaycaster>();
            hud = UIFactory.Stretch(UIFactory.Rect("HUD", transform));
            var track = UIFactory.Rounded(theme, hud, "XP", Palette.Surface, 6f);
            UIFactory.Place(track.rectTransform, UIFactory.TopCenter, UIFactory.TopCenter, new Vector2(0f, -110f), new Vector2(620f, 20f));
            xpFill = UIFactory.Image(track.transform, "Progress", new Color(0.3f, 0.9f, 0.85f), theme != null ? theme.white : null);
            UIFactory.Stretch(xpFill.rectTransform, 2f, 2f, 2f, 2f);
            xpFill.type = Image.Type.Filled; xpFill.fillMethod = Image.FillMethod.Horizontal;
            xpLabel = Text(hud, "XPLabel", "", 16f, Vector2.zero, new Vector2(700f, 24f));
            UIFactory.Place(xpLabel.rectTransform, UIFactory.TopCenter, UIFactory.TopCenter, new Vector2(0f, -140f), new Vector2(700f, 24f));
            timerLabel = Text(hud, "Rewards", "", 16f, Vector2.zero, new Vector2(700f, 24f));
            UIFactory.Place(timerLabel.rectTransform, UIFactory.TopCenter, UIFactory.TopCenter, new Vector2(0f, -170f), new Vector2(1200f, 54f));
            buildLabel = Text(hud, "Build", "", 16f, Vector2.zero, new Vector2(300f, 470f));
            buildLabel.alignment = TextAlignmentOptions.TopLeft;
            UIFactory.Place(buildLabel.rectTransform, UIFactory.TopLeft, UIFactory.TopLeft, new Vector2(28f, -160f), new Vector2(300f, 470f));
            for (int i = 0; i < inventory.Length; i++)
            {
                int slot = i;
                Button b = UIFactory.Button(theme, hud, "Item" + i, "EMPTY", ButtonStyle.Secondary, new Vector2(112f, 78f), 16f);
                UIFactory.Place((RectTransform)b.transform, UIFactory.BottomRight, UIFactory.BottomRight, new Vector2(-30f - (3 - i) * 122f, 32f), new Vector2(112f, 78f));
                inventoryFrames[i] = UIFactory.Outline(theme, b.transform, Palette.Border, 8f);
                b.onClick.AddListener(() => { if (!OfferOpen && CanInteract()) items.Activate(slot); });
                var handle = b.gameObject.AddComponent<RiftHoverHandle>(); handle.ui = this; handle.itemSlot = i;
                inventory[i] = b;
            }
            for (int i = 0; i < activeButtons.Length; i++)
            {
                int active = i;
                Button b = UIFactory.Button(theme, hud, "ExtraActive" + i, activeNames[i], ButtonStyle.Secondary, new Vector2(170f, 48f), 17f);
                UIFactory.Place((RectTransform)b.transform, UIFactory.BottomCenter, UIFactory.BottomCenter, new Vector2(-95f + 190f * i, 150f), new Vector2(170f, 48f));
                b.onClick.AddListener(() => { if (!OfferOpen && CanInteract()) runtime.Activate(active); });
                activeButtons[i] = b; b.gameObject.SetActive(false);
            }
            modal = UIFactory.Stretch(UIFactory.Rect("Choice", transform));
            UIFactory.Stretch(UIFactory.Image(modal, "Shade", Palette.Overlay, theme != null ? theme.white : null, true).rectTransform);
            title = Text(modal, "Title", "", 40f, new Vector2(0f, 325f), new Vector2(1400f, 60f));
            cards = UIFactory.Rect("Cards", modal);
            UIFactory.Place(cards, UIFactory.Center, UIFactory.Center, new Vector2(0f, 30f), new Vector2(1100f, 450f));
            reroll = UIFactory.Button(theme, modal, "Reroll", "REROLL", ButtonStyle.Secondary, new Vector2(300f, 48f));
            UIFactory.Place((RectTransform)reroll.transform, UIFactory.Center, UIFactory.Center, new Vector2(0f, -255f), new Vector2(300f, 48f));
            reroll.onClick.AddListener(() => { if (CanInteract() && !ItemOffer && progress.Reroll()) ShowAugments(); });
            modal.gameObject.SetActive(false);
            tooltip = UIFactory.Rounded(theme, transform, "Details", Palette.BgElevated, 10f);
            UIFactory.Outline(theme, tooltip.transform, Palette.BorderStrong, 10f);
            tooltip.gameObject.AddComponent<CanvasGroup>().blocksRaycasts = false;
            tooltipText = Text(tooltip.transform, "Text", "", 18f, Vector2.zero, new Vector2(1080f, 140f));
            tooltipText.alignment = TextAlignmentOptions.TopLeft;
            UIFactory.Stretch(tooltipText.rectTransform, 18f, 18f, 14f, 14f);
            tooltip.gameObject.SetActive(false);
        }

        private bool CanInteract() => flow == null || flow.CurrentState == GameFlowController.State.Playing;

        private void ClearCards()
        {
            for (int i = cards.childCount - 1; i >= 0; i--) { cards.GetChild(i).gameObject.SetActive(false); Destroy(cards.GetChild(i).gameObject); }
            HideTooltip();
        }

        private Button Card(int index, string name, string glyph, string body, string detail, RiftRarity rarity)
        {
            Color color = RiftRewards.Color(rarity);
            Button b = UIFactory.Button(theme, cards, "Card" + index, "", ButtonStyle.Secondary, new Vector2(330f, 430f));
            UIFactory.Place((RectTransform)b.transform, UIFactory.Center, UIFactory.Center, new Vector2((index - 1) * 360f, 0f), new Vector2(330f, 430f));
            UIFactory.Outline(theme, b.transform, color, 12f);
            Text(b.transform, "Glyph", glyph, 44f, new Vector2(0f, 155f), new Vector2(290f, 60f)).color = color;
            var nameText = Text(b.transform, "Name", name, 24f, new Vector2(0f, 90f), new Vector2(300f, 50f));
            UIFactory.FitText(nameText, 17f);
            Text(b.transform, "Tier", rarity.ToString().ToUpperInvariant(), 14f, new Vector2(0f, 45f), new Vector2(290f, 24f)).color = color;
            var description = Text(b.transform, "Description", body, 17f, new Vector2(0f, -72f), new Vector2(290f, 195f));
            description.alignment = TextAlignmentOptions.TopLeft;
            UIFactory.FitText(description, 13f);
            var hover = b.gameObject.AddComponent<RiftHoverHandle>(); hover.ui = this; hover.detail = detail;
            int slot = index;
            b.onClick.AddListener(() => { if (!CanInteract()) return; if (ItemOffer) scenario.PickItem(slot); else scenario.PickAugment(slot); });
            return b;
        }

        public void ShowAugments()
        {
            ClearCards(); ItemOffer = false;
            title.text = progress.UpgradeOffer ? "ASCEND AN OWNED AUGMENT / TIER UPGRADE" : $"CHOOSE AN AUGMENT  /  LEVEL {progress.Level}";
            for (int i = 0; i < progress.Offers.Length; i++)
            {
                RiftAugment a = progress.Offers[i];
                if (a == null) continue;
                int rank = progress.Rank(a.effect);
                string level = a.effect == RiftEffect.Recovery ? "REPEATABLE" : a.Evolution ? "EVOLUTION" : $"LEVEL {rank} > {rank + 1} / {a.maxLevel}";
                if (progress.UpgradeOffer) level = a.effect == RiftEffect.Recovery ? "ALL OWNED POWERS ARE PRISMATIC / HEAL 80" : progress.Tier(a) + " > " + (RiftRarity)((int)progress.Tier(a) + 1) + "\n+40% base strength; weapons also fire faster. Prismatic Northpin fires three needles.";
                Card(i, a.name, a.glyph, level + "\n\n" + a.description, a.name + "  |  " + level + "\n" + a.description, progress.UpgradeOffer && a.effect != RiftEffect.Recovery ? (RiftRarity)((int)progress.Tier(a) + 1) : progress.Tier(a));
                int slot = i;
                Button ban = UIFactory.Button(theme, cards, "Banish" + i, $"BANISH ({progress.Banishes})", ButtonStyle.Ghost, new Vector2(280f, 32f), 14f);
                UIFactory.Place((RectTransform)ban.transform, UIFactory.Center, UIFactory.Center, new Vector2((i - 1) * 360f, -245f), new Vector2(280f, 32f));
                ban.interactable = !progress.UpgradeOffer && !progress.IsStarter && progress.Banishes > 0 && a.effect != RiftEffect.Recovery;
                ban.onClick.AddListener(() => { if (CanInteract() && progress.Banish(slot)) ShowAugments(); });
            }
            reroll.gameObject.SetActive(!progress.UpgradeOffer);
            UIFactory.Label(reroll).text = $"REROLL ({progress.Rerolls})";
            reroll.interactable = progress.Rerolls > 0;
            Open();
        }

        public void ShowItems(SurvivorItem[] offers, RiftRarity[] tiers)
        {
            ClearCards(); ItemOffer = true; title.text = "CHOOSE A RELIC";
            for (int i = 0; i < offers.Length; i++)
            {
                if (offers[i] == null) continue;
                string detail = ItemDescription(offers[i], tiers[i]);
                Card(i, offers[i].displayName, offers[i].glyph, detail, offers[i].displayName + "\n" + detail, tiers[i]);
            }
            reroll.gameObject.SetActive(false); Open();
        }

        private static string ItemDescription(SurvivorItem it, RiftRarity rarity)
        {
            var text = new StringBuilder();
            foreach (string line in it.StatLines(RiftRewards.StatMultiplier(rarity))) text.AppendLine(line);
            text.AppendLine(it.passiveText);
            if (it.cooldown > 0f) text.AppendLine($"Passive: {it.cooldown:0.#} s base cooldown.");
            if (it.HasActive) text.AppendLine(it.activeText);
            if (it.group != ItemGroup.None) text.AppendLine("Group: " + it.group + " (one item per group).");
            text.Append("Rarity boosts stats and eligible item effects. Augments can further amplify procs.");
            return text.ToString();
        }

        private void Open()
        {
            OfferOpen = true; modal.gameObject.SetActive(true);
            Time.timeScale = 0f; player.InputEnabled = false;
            player.Motor.Stop(); player.Attack.ClearOrders();
            player.Abilities.CancelAiming(); player.Abilities.CancelCharge();
            CursorService.Instance?.SetGameplayMode(false);
        }

        public void CloseOffer(bool resume = true)
        {
            bool wasOpen = OfferOpen;
            OfferOpen = false; modal.gameObject.SetActive(false); HideTooltip();
            if (wasOpen && resume && CanInteract())
            {
                Time.timeScale = 1f; player.InputEnabled = !items.InStasis && !player.ScenarioControlLocked;
                CursorService.Instance?.SetGameplayMode(true);
            }
        }

        public void Refresh(float elapsed, float duration, float nextItem)
        {
            xpFill.fillAmount = progress.AtLevelCap ? 1f : progress.Xp / progress.Required;
            xpLabel.text = $"LEVEL {progress.Level}   XP {progress.Xp:0} / {progress.Required}";
            string next = items.owned.Count < items.slots.Length ? $"NEXT RELIC {Mathf.Max(0f, nextItem - elapsed):0}s" : "RELIC SLOTS FULL";
            timerLabel.text = $"ASTRAL FOUNDRY   {Mathf.Max(0f, duration - elapsed):0}s LEFT   /   {next}\n{scenario.WorldStatus}";
            var build = new StringBuilder("AUGMENTS\n");
            foreach (RiftAugment a in RiftAugmentCatalog.All) if (progress.Rank(a.effect) > 0) build.Append(a.name).Append("  ").Append(progress.Rank(a.effect)).Append('/').Append(a.maxLevel).Append(" [").Append(progress.Tier(a)).AppendLine("]");
            buildLabel.text = build.ToString();
            for (int i = 0; i < inventory.Length; i++)
            {
                OwnedItem o = items.slots[i];
                string key = InputManager.Instance != null ? InputManager.Instance.BindingShort(GameAction.Item1 + i) : (i + 1).ToString();
                string text = key + "\nEMPTY";
                if (o != null)
                {
                    float cooldown = items.SlotCooldownLeft(o.item, out _);
                    text = key + "  " + o.item.glyph + "\n" + (cooldown > 0f ? cooldown.ToString("0.0") : o.item.HasActive ? "USE" : "READY");
                }
                UIFactory.Label(inventory[i]).text = text;
                inventoryFrames[i].color = o != null && rarities.TryGetValue(o.item, out RiftRarity tier) ? RiftRewards.Color(tier) : Palette.Border;
            }
            for (int i = 0; i < activeButtons.Length; i++)
            {
                bool has = runtime.HasActive(i); activeButtons[i].gameObject.SetActive(has);
                if (has) UIFactory.Label(activeButtons[i]).text = activeNames[i] + (runtime.ActiveCooldown(i) > 0f ? $"  {runtime.ActiveCooldown(i):0.0}s" : "  READY");
            }
        }

        internal void ShowTooltip(string detail, int itemSlot)
        {
            if (!CanInteract()) return;
            if (itemSlot >= 0)
            {
                OwnedItem o = items.slots[itemSlot]; if (o == null || OfferOpen) return;
                detail = o.item.displayName + "\n" + ItemDescription(o.item, rarities.TryGetValue(o.item, out RiftRarity r) ? r : RiftRarity.Silver);
                detail += $"\nEffective cooldown: {items.SlotCooldownLeft(o.item, out float total):0.0}s left / {total:0.0}s.";
            }
            if (string.IsNullOrEmpty(detail)) return;
            tooltipText.text = detail;
            UIFactory.Place(tooltip.rectTransform, UIFactory.Center, UIFactory.Center, new Vector2(0f, OfferOpen ? -405f : -310f), new Vector2(1140f, 180f));
            tooltip.transform.SetAsLastSibling(); tooltip.gameObject.SetActive(true);
        }
        internal void HideTooltip() { if (tooltip != null) tooltip.gameObject.SetActive(false); }

        private void LateUpdate()
        {
            bool playing = CanInteract();
            bool results = flow != null && flow.CurrentState == GameFlowController.State.Results;
            hud.gameObject.SetActive(!results && (flow == null || flow.CurrentState != GameFlowController.State.Paused));
            modal.gameObject.SetActive(OfferOpen && playing);
            if (!playing) HideTooltip();
            if (OfferOpen && playing)
            {
                Time.timeScale = 0f; player.InputEnabled = false;
                CursorService.Instance?.SetGameplayMode(false);
            }
        }
    }
}
