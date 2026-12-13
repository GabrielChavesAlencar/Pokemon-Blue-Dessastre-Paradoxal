# frozen_string_literal: true
require_relative "alola_primary_v01_route3_bridge_native"
require_relative "alola_primary_v01_route3_return"

module AlolaPrimaryV01Route3ReturnProbe
  R=BlueAlolaV01Route3Return
  B=AlolaPrimaryV01Route3BridgeProbe
  H=B::H
  A=B::A
  J=B::J
  N=B::N
  IKI=[6000,30,36].freeze
  MARK="ALOLA_PRIMARY_V01_ROUTE3_TO_IKI_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_ROUTE3_TO_IKI_REOPEN_OK"

  def self.walk(tag)
    $player.autosave_steps=0
    mid=tag.include?("route1") || tag=="iki" ? 6010 : 6012
    File.readlines("Data/alola-primary-v01-route3-return-#{tag}.csv",chomp:true).each do |line|
      dir,x,y=line.split(",").map { |v| Integer(v) }
      N.step(dir,[mid,x,y])
    end
  end

  def self.port(key,blocked:false)
    map,_,id,_,stand,face,_,args=R::PORTS.fetch(key)
    at=[map,*stand]
    J::Y.action(id,face,at,blocked ? at : args[1,3],blocked ? face : args[4],timeout:75)
  end

  def self.into_iki
    J::Y.action(4,8,[6010,8,4],IKI,8,timeout:75)
  end

  def self.out_iki
    J::Y.action(1,2,IKI,[6010,8,4],2,timeout:75)
  end

  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Iki return save outside QA")
    previous=File.binread(slot)
    data=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(data),"invalid south return predecessor")
    SaveData.mark_values_as_unloaded
    Game.load(data)
    A.need(R.ready? && B::B.released? && !R.into_route1?,"south return lacks its paired owned events or actual actor")
    AlolaIkiSeamSaveBoundary.install!
    $player.autosave_steps=0
    $game_system.encounter_disabled=true
    B::B.install!
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    story=H::T.state
    case phase
    when "route3_return_v01"
      A.need(A.position==B::MID,"south return must use the native midspan checkpoint")
      J::H.scene(box) do
        B.deck_leg(28..30,2,B::SOUTH)
        walk("south")
        field=H::T::FIELD
        before=$PokemonGlobal.instance_variable_get(field)
        begin
          $PokemonGlobal.instance_variable_set(field,story.merge("rival"=>"won").freeze)
          port(:into_route1,blocked:true)
        ensure
          $PokemonGlobal.instance_variable_set(field,before)
        end
        port(:into_route1)
        walk("iki")
        into_iki
      end
      marker=MARK
    when "route3_return_v01_cold"
      A.need(A.position==IKI,"Iki checkpoint lost after reopening")
      J::H.scene(box) do
        out_iki
        walk("back-route1")
        port(:into_route3)
        walk("back-bridge")
        walk("south")
        port(:into_route1)
        walk("iki")
        into_iki
      end
      marker=COLD
    else
      raise "unknown south return phase"
    end
    A.need(H::T.state==story && A.position==IKI && $PokemonGlobal.bridge==0 &&
      File.binread(slot)==previous && Dir.empty?(box),"south return changed campaign state or a previous save")
    A.need(Game.save("File A",safe:true),"could not save the return to Iki") if marker==MARK
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,6000,3].join(","))
    puts marker
  end
end
