using MobaTrainer.Core;
using UnityEngine;

namespace MobaTrainer.Gameplay
{
    /// <summary>
    /// Ground preview while aiming: a range ring around the caster plus the ability's shape
    /// (line, circle, blink/dash destination). Also used for the attack-range ring during attack-move.
    /// </summary>
    public class CastIndicator : MonoBehaviour
    {
        [Header("Markers")]
        public GroundMarker rangeRing;
        public GroundMarker shape;
        public GroundMarker destination;
        public GroundMarker attackRangeRing;

        [Header("Colours")]
        public Color rangeColor = new Color(1f, 1f, 1f, 0.28f);
        public Color shapeColor = Palette.SpellAzure.WithAlpha(0.26f);
        [Tooltip("Crisp-edged material for the aim shapes.")]
        public Material shapeMaterial;
        public Color attackRangeColor = Palette.Danger.WithAlpha(0.55f);

        private Mesh unitRing;
        private Mesh unitDisc;
        private Mesh destRing;
        private Mesh lineMesh;
        private float lineLength = -1f;
        private float lineWidth = -1f;

        private void Awake()
        {
            unitRing = MeshFactory.Ring(1f, 0.035f, 0.02f, 128);
            unitDisc = MeshFactory.Disc(1f, 0.6f, 1f, 0.03f, 64);
            if (shape != null && shapeMaterial != null) shape.SetMaterial(shapeMaterial);
            destRing = MeshFactory.Ring(0.5f, 0.07f, 0.03f, 48);
            HideAbility();
            HideAttackRange();
        }

        public void HideAbility()
        {
            if (rangeRing != null) rangeRing.gameObject.SetActive(false);
            if (shape != null) shape.gameObject.SetActive(false);
            if (destination != null) destination.gameObject.SetActive(false);
        }

        public void HideAttackRange()
        {
            if (attackRangeRing != null) attackRangeRing.gameObject.SetActive(false);
        }

        public void ShowAttackRange(Vector3 casterPos, float edgeRange)
        {
            if (attackRangeRing == null) return;
            attackRangeRing.gameObject.SetActive(true);
            attackRangeRing.Set(unitRing, casterPos, Quaternion.identity, new Vector3(edgeRange, 1f, edgeRange), attackRangeColor, 0.04f);
        }

        private Mesh chargeMesh;
        private float chargeLen = -1f, chargeWidth = -1f;

        /// <summary>Charging beam: the line grows with the charge; the ring shows the full range.</summary>
        public void ShowCharge(AbilityDefinition ability, Vector3 casterPos, Vector3 cursor, float length)
        {
            Vector3 dir = cursor - casterPos;
            dir.y = 0f;
            Vector3 dirN = dir.sqrMagnitude > 0.000001f ? dir.normalized : Vector3.forward;
            float len = Mathf.Max(0.5f, Mathf.Round(length * 10f) / 10f);   // cached per 0.1 unit
            if (!Mathf.Approximately(len, chargeLen) || !Mathf.Approximately(chargeWidth, ability.size))
            {
                chargeLen = len;
                chargeWidth = ability.size;
                chargeMesh = MeshFactory.Rect(len, ability.size, 0.05f);
            }
            rangeRing.gameObject.SetActive(true);
            rangeRing.Set(unitRing, casterPos, Quaternion.identity, new Vector3(ability.range, 1f, ability.range), rangeColor, 0.035f);
            shape.gameObject.SetActive(true);
            shape.Set(chargeMesh, casterPos, Quaternion.LookRotation(dirN, Vector3.up), Vector3.one, shapeColor, 0.03f);
            destination.gameObject.SetActive(false);
        }

        /// <summary>Draws the preview for <paramref name="ability"/> aimed at <paramref name="cursor"/>.</summary>
        public void ShowAbility(AbilityDefinition ability, Vector3 casterPos, Vector3 cursor)
        {
            Vector3 dir = cursor - casterPos;
            dir.y = 0f;
            float dist = dir.magnitude;
            Vector3 dirN = dist > 0.001f ? dir / dist : Vector3.forward;
            Quaternion rot = Quaternion.LookRotation(dirN, Vector3.up);

            rangeRing.gameObject.SetActive(true);
            rangeRing.Set(unitRing, casterPos, Quaternion.identity, new Vector3(ability.range, 1f, ability.range), rangeColor, 0.035f);

            switch (ability.shape)
            {
                case AbilityShape.LinearSkillshot:
                {
                    if (!Mathf.Approximately(lineLength, ability.range) || !Mathf.Approximately(lineWidth, ability.size))
                    {
                        lineLength = ability.range;
                        lineWidth = ability.size;
                        lineMesh = MeshFactory.Rect(lineLength, lineWidth, 0.05f);
                    }
                    shape.gameObject.SetActive(true);
                    shape.Set(lineMesh, casterPos, rot, Vector3.one, shapeColor, 0.03f);
                    destination.gameObject.SetActive(false);
                    break;
                }
                case AbilityShape.CircleSkillshot:
                {
                    Vector3 center = casterPos + dirN * Mathf.Min(dist, ability.range);
                    shape.gameObject.SetActive(true);
                    shape.Set(unitDisc, center, Quaternion.identity, new Vector3(ability.size, 1f, ability.size), shapeColor, 0.03f);
                    if (ability.centerRadius > 0f)
                    {
                        // Bullseye ring inside the aim circle.
                        destination.gameObject.SetActive(true);
                        destination.Set(unitRing, center, Quaternion.identity, new Vector3(ability.centerRadius, 1f, ability.centerRadius), shapeColor.WithAlpha(0.95f), 0.035f);
                    }
                    else destination.gameObject.SetActive(false);
                    break;
                }
                case AbilityShape.ConeVolley:
                    rangeRing.gameObject.SetActive(false);
                    destination.gameObject.SetActive(false);
                    shape.gameObject.SetActive(true);
                    shape.Set(MeshFactory.Sector(ability.range, ability.coneAngle, 0.05f), casterPos, rot, Vector3.one, shapeColor, 0.03f);
                    break;
                case AbilityShape.Sentry:
                {
                    Vector3 spot = Arena.ClampStatic(casterPos + dirN * Mathf.Min(dist, ability.range), 0.5f);
                    shape.gameObject.SetActive(true);
                    shape.Set(unitDisc, spot, Quaternion.identity, new Vector3(0.5f, 1f, 0.5f), shapeColor, 0.03f);
                    destination.gameObject.SetActive(true);
                    destination.Set(unitRing, spot, Quaternion.identity, new Vector3(ArsenalData.SentryRange, 1f, ArsenalData.SentryRange), shapeColor, 0.035f);
                    break;
                }
                case AbilityShape.Blink:
                case AbilityShape.ShiftBolt:
                case AbilityShape.Dash:
                {
                    float reach = ability.shape == AbilityShape.Dash ? ability.range : Mathf.Min(dist, ability.range);
                    Vector3 dest = Arena.ClampStatic(casterPos + dirN * reach, 0.65f);
                    shape.gameObject.SetActive(false);
                    destination.gameObject.SetActive(true);
                    destination.Set(destRing, dest, Quaternion.identity, Vector3.one * 1.4f, shapeColor.WithAlpha(0.9f), 0.035f);
                    break;
                }
                default:
                    HideAbility();
                    break;
            }
        }
    }
}
