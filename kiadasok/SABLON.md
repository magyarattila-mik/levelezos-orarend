Levelezős órarend <<vX.Y.Z>> – mi változott, mit érdemes kipróbálni
====================================================================

Kiadás napja: <<ÉÉÉÉ-HH-NN>>
Frissítés: dupla kattintás a frissit.bat fájlra (letölti és telepíti a legújabb kiadást, bejelentkezés nélkül).
Az adataidhoz a frissítés nem nyúl. A zipet ne bontsd ki a meglévő mappádra; ha mégis megtörténik, a saját adataid akkor sem íródnak felül.

Mi változott
------------
<<Minden kiadásnál a kézikönyv is frissül: igazítsd a kezikonyv/KEZIKONYV.md szövegét a változásokhoz, és írd át az első sorát (kezikonyv-verzio) a kiadás számára. Enélkül a Kiadás folyamat megáll.>>
<<Egy-egy mondat változásonként, a felhasználó szemével: mit lát vagy mit tud mostantól másképp. Belső átalakítás ne kerüljön ide.>>
1. <<...>>

Mit érdemes kipróbálni a valódi adatokon
----------------------------------------
<<Változásonként egy rövid, lépésenként követhető próba, és hogy mi a jó eredmény. Öt percnél ne legyen hosszabb egyik sem.>>

[ ] 1. <<A próba neve>>
      Lépések:   <<mit nyiss meg, mire kattints>>
      Jó, ha:    <<mit kell látnod>>

Minden kiadásnál (gyors ellenőrzés, kb. 10 perc)
------------------------------------------------
[ ] A. A frissit.bat lefutott, a VERZIO.txt az új számot mutatja, és a régi órarended megvan (a böngészőben megnyitva ugyanazt látod, mint előtte).
[ ] B. futtat.bat 2  (kétperces futás): a végén megnyílik a böngésző, az Ellenőrzés nézetben nincs kemény hiba.
[ ] C. A Szerkesztés bekapcsolása után egy alkalom áthúzható, a Ctrl+Z visszavonja, újratöltés után a módosítás megmarad.
[ ] D. Az eredmény mappában megvan a két Excel (orarendjavaslat.xlsx, oktatoi_orarendek_javaslat.xlsx), és megnyithatók.

Ismert korlátok ebben a kiadásban
---------------------------------
<<Ami még nincs kész vagy furcsán viselkedhet. Ha nincs ilyen: „Nincs ismert korlát.”>>

Ha valami nem jó
----------------
Írd meg, melyik pontnál akadtál el, mit vártál és mit láttál. Sokat segít:
 - képernyőkép a böngészőről,
 - a fekete ablak utolsó sorainak szövege,
 - az eredmeny mappa érintett almappájának neve (például 2027-01-12_1430).
Valódi adatot tartalmazó fájlt ne tölts fel a GitHubra; e-mailben vagy a közös mappán keresztül küldd.
