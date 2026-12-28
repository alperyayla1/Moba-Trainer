using System;
using MobaTrainer.Core;
using MobaTrainer.Gameplay;
using MobaTrainer.Persistence;
using MobaTrainer.UI;
using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace MobaTrainer.RiftSurvivor
{
    /// <summary>Mode-local character gate and permanent upgrade shop before every menu entry.</summary>
    public sealed class RiftLobby : MonoBehaviour
    {
        private UITheme theme;
        private RiftSurvivorScenario scenario;
        private Action start;
        private RectTransform panel;
        private TextMeshProUGUI header,notice;
        private readonly Button[] heroes=new Button[3], upgrades=new Button[3];
        private Button launch;
        private int selected;
        private string message;
        private static RiftLobby open;
        public static void Show(RiftSurvivorScenario scenario,UITheme theme,Action start)
        {
            if(open!=null) { open.gameObject.SetActive(false); Destroy(open.gameObject); }
            var go=new GameObject("StarfallCamp",typeof(RectTransform));
            open=go.AddComponent<RiftLobby>(); open.scenario=scenario; open.theme=theme; open.start=start;
            int wanted=SettingsManager.Current.hero;
            open.selected=RiftMetaStore.HeroUnlocked(wanted)?wanted:0;
            open.message=RiftMetaStore.HeroUnlocked(wanted)?"Choose a hero. Permanent upgrades apply only to Starfall Circuit.":"Your Settings hero is locked here. Wayfarer (anime) is selected for this mode.";
            open.Build(); open.Refresh();
        }
        private TextMeshProUGUI Text(string name,string text,float size,Vector2 at,Vector2 dimensions)
        {
            var label=UIFactory.Text(theme,panel,name,text,size,Palette.Text,TextAlignmentOptions.Center,TextWeight.Medium);
            UIFactory.Place(label.rectTransform,UIFactory.Center,UIFactory.Center,at,dimensions);
            label.textWrappingMode=TextWrappingModes.Normal; return label;
        }
        private Button Button(string name,string label,Vector2 at,Vector2 dimensions,ButtonStyle style=ButtonStyle.Secondary)
        {
            // UIFactory.Button creates no label for an empty string; Refresh fills every label later,
            // so always start with a placeholder (an empty label made Build throw and lose the Start button).
            var b=UIFactory.Button(theme,panel,name,string.IsNullOrEmpty(label)?" ":label,style,dimensions,18);
            UIFactory.Place((RectTransform)b.transform,UIFactory.Center,UIFactory.Center,at,dimensions);
            TextMeshProUGUI t=UIFactory.Label(b);
            if(t!=null)
            {
                UIFactory.FitText(t,12);
                t.textWrappingMode=TextWrappingModes.Normal;
                t.richText=true;
                t.rectTransform.offsetMin=new Vector2(14,10); t.rectTransform.offsetMax=new Vector2(-14,-10);
            }
            return b;
        }
        private void Build()
        {
            var canvas=gameObject.AddComponent<Canvas>(); canvas.renderMode=RenderMode.ScreenSpaceOverlay; canvas.sortingOrder=15;
            var scaler=gameObject.AddComponent<CanvasScaler>(); scaler.uiScaleMode=CanvasScaler.ScaleMode.ScaleWithScreenSize; scaler.referenceResolution=new Vector2(1920,1080); scaler.matchWidthOrHeight=.5f;
            gameObject.AddComponent<GraphicRaycaster>();
            UIFactory.Stretch(UIFactory.Image(transform,"Shade",Palette.Overlay,theme!=null?theme.white:null,true).rectTransform);
            var surface=UIFactory.Rounded(theme,transform,"Camp",Palette.BgElevated,16); panel=surface.rectTransform;
            UIFactory.Place(panel,UIFactory.Center,UIFactory.Center,Vector2.zero,new Vector2(1100,790));
            header=Text("Title","",32,new Vector2(0,325),new Vector2(1000,65));
            Text("Map","ASTRAL FOUNDRY / five shuffled guardians / final encounter at 18:00",20,new Vector2(0,265),new Vector2(1000,40));
            string[] names={"Wayfarer (anime)","Wayfarer (classic)","Arcanist"};
            for(int i=0;i<3;i++)
            {
                int index=i;
                heroes[i]=Button("Hero"+i,names[i],new Vector2((i-1)*330,150),new Vector2(310,140));
                heroes[i].onClick.AddListener(()=>
                {
                    if(!RiftMetaStore.HeroUnlocked(index) && !RiftMetaStore.BuyHero(index)) message=RiftMetaStore.HeroCondition(index);
                    else { selected=index; message="Selected "+names[index]+". Your global hero setting is retained."; }
                    Refresh();
                });
            }
            Text("UpgradeHeading","PERMANENT UPGRADES / small bonuses for future runs",21,new Vector2(0,35),new Vector2(1000,35));
            for(int i=0;i<3;i++)
            {
                int track=i;
                upgrades[i]=Button("Upgrade"+i,"",new Vector2((i-1)*330,-65),new Vector2(310,125));
                upgrades[i].onClick.AddListener(()=> { message=RiftMetaStore.BuyUpgrade(track)?"Upgrade saved.":"Earn more Stardust in a completed run."; Refresh(); });
            }
            notice=Text("Notice","",18,new Vector2(0,-185),new Vector2(970,80));
            launch=Button("Start","ENTER CIRCUIT",new Vector2(175,-305),new Vector2(310,55),ButtonStyle.Primary);
            launch.onClick.AddListener(()=>
            {
                if(!RiftMetaStore.HeroUnlocked(selected)) return;
                scenario.HeroIndex=selected; gameObject.SetActive(false); Destroy(gameObject); start?.Invoke();
            });
            Button("Back","BACK",new Vector2(-175,-305),new Vector2(310,55)).onClick.AddListener(()=> { gameObject.SetActive(false); Destroy(gameObject); });
        }
        private void Refresh()
        {
            RiftMetaData data=RiftMetaStore.Data;
            header.text=$"STARFALL CAMP / {data.currency} STARDUST";
            string[] names={"Wayfarer (anime)","Wayfarer (classic)","Arcanist"};
            for(int i=0;i<heroes.Length;i++)
            {
                bool unlocked=RiftMetaStore.HeroUnlocked(i);
                string state=unlocked
                    ?(i==selected?"<color=#F5C451>SELECTED</color>":"<color=#8C8C94>click to select</color>")
                    :$"<color=#FF6B6B>LOCKED</color>  <color=#8C8C94>/ {(i==1?80:160)} Stardust</color>\n<size=80%><color=#8C8C94>{RiftMetaStore.HeroCondition(i)}</color></size>";
                SetLabel(heroes[i],$"<size=125%><b>{names[i]}</b></size>\n{state}");
            }
            string[] tracks={"Living Thread / +12 max HP","Field Notes / +0.08 XP radius","Spare Ink / +1 reroll"};
            for(int i=0;i<upgrades.Length;i++)
            {
                int rank=RiftMetaStore.UpgradeRank(i), cap=RiftMetaStore.UpgradeCap(i);
                SetLabel(upgrades[i],$"<b>{tracks[i]}</b>\nRank {rank}/{cap}"+(rank>=cap?"  <color=#F5C451>MAX</color>":$"\n<color=#8C8C94>{RiftMetaStore.UpgradeCost(i)} Stardust</color>"));
                upgrades[i].interactable=rank<cap && data.currency>=RiftMetaStore.UpgradeCost(i);
            }
            notice.text=message; launch.interactable=RiftMetaStore.HeroUnlocked(selected);
        }

        private static void SetLabel(Button b,string text)
        {
            TextMeshProUGUI t=b!=null?UIFactory.Label(b):null;
            if(t!=null) t.text=text;
        }
    }
}
