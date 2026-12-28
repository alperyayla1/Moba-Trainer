using UnityEngine;
using UnityEngine.EventSystems;

namespace MobaTrainer.RiftSurvivor
{
    /// <summary>Pointer forwarding for card and inventory descriptions.</summary>
    public sealed class RiftHoverHandle : MonoBehaviour, IPointerEnterHandler, IPointerExitHandler
    {
        public RiftUI ui;
        public string detail;
        public int itemSlot = -1;
        public void OnPointerEnter(PointerEventData eventData) => ui.ShowTooltip(detail, itemSlot);
        public void OnPointerExit(PointerEventData eventData) => ui.HideTooltip();
    }
}
