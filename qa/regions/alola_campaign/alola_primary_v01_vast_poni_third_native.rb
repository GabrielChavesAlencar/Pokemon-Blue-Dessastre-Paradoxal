# frozen_string_literal: true
require_relative "alola_primary_v01_vast_poni_caves_native"
require_relative "alola_primary_v01_vast_poni_third"
module AlolaPrimaryV01VastPoniThirdProbe
  T=BlueAlolaV01VastPoniThird
  P=AlolaPrimaryV01VastPoniCavesProbe
  A=P::A
  H=P::H
  N=P::N
  J=AlolaPrimaryV01AetherDepartPoniProbe::J
  R=AlolaPrimaryV01MachampShoveProbe
  I=AlolaPrimaryV01PoniStonePuzzleProbe
  MARK="ALOLA_PRIMARY_V01_VAST_PONI_THIRD_GALLERY_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_VAST_PONI_THIRD_GALLERY_REOPEN_OK"
  def self.walk(tag,m)
    $player.autosave_steps=0
    File.readlines("Data/alola-primary-v01-vast-poni-third-#{tag}.csv",chomp:true).each do |row|
      d,x,y=row.split(",").map { |v| Integer(v) }
      N.step(d,[m,x,y])
    end
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    A.need(BlueAlolaV01IkiGrandTrial.prepare_catalog! && BlueAlolaV01FirstNihilego.prepare_catalog! &&
      BlueAlolaV01SophoclesTrial.prepare_catalog! && T::C::E::G::F.prepare_catalog! &&
      T::C::E::M::B::C::F.prepare_catalog!,"third canyon gallery catalog unavailable")
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"third canyon save outside QA")
    old=File.binread(slot)
    doc=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(doc),"third canyon gallery needs the two previous ledges")
    SaveData.mark_values_as_unloaded
    Game.load(doc)
    AlolaIkiSeamSaveBoundary.install!
    A.need(T.install! && T.ready?,"third canyon Machamp hooks not installed")
    $game_system.encounter_disabled=true
    Input.singleton_class.prepend(I::InputRide)
    I.shove=false
    inv=T::C::E::INV.inventory
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    if phase=="vast_poni_third_v01"
      A.need(A.position==[6079,43,6] && T.state==0,"third gallery was precleared")
      H.scene(box) do
        walk(:outside,6079)
        J::Y.action(9,8,[6079,36,29],[6110,9,30],8,timeout:160)
        walk(:rock,6110)
        A.need(!$game_player.passable?(23,20,8) && !T.cross?(:ladder_up),"unmoved third cave block did not block passage")
        A.need(R.pager==1 && T::M.mounted?,"Machamp not mounted in third canyon gallery")
        I.shove=true
        N.step(8,[6110,23,19])
        A.need(T.state==1,"first shove moved the wrong block")
        N.step(8,[6110,23,18])
        I.shove=false
        A.need(T.state==2 && T.rock && [T.rock.x,T.rock.y]==[23,17],"second shove did not store the correct rail")
        A.need(R.pager==1 && !T::M.mounted?,"Machamp did not dismount before the ladder")
        walk(:after,6110)
        J::Y.action(2,8,[6110,25,18],[6110,23,11],8,timeout:160)
        walk(:ledge,6110)
        J::Y.action(4,8,[6110,29,9],[6079,39,16],2,timeout:160)
        A.need(T.cleared? && !T::M.mounted?,"third gallery did not exit to final valley")
        walk(:end,6079)
      end
      A.need(A.position==[6079,43,6],"third gallery did not lead to closed trial approach")
      mark=MARK
    elsif phase=="vast_poni_third_v01_cold"
      A.need(A.position==[6079,43,6] && T.cleared? && !T::M.mounted?,"third gallery movement did not persist")
      mark=COLD
    else
      raise "unknown third canyon gallery phase"
    end
    A.need(T::C::E::INV.inventory==inv && File.binread(slot)==old && Dir.empty?(box),"third gallery changed an earlier save")
    A.need(Game.save("File A",safe:true),"could not save third Vast Poni gallery") if mark==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,mark,6110,5].join(","))
    puts mark
  ensure
    I.shove=false
  end
end
