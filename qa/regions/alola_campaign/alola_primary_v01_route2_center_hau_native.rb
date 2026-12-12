# frozen_string_literal: true
require_relative "alola_primary_v01_verdant_gallery_native"
require_relative "alola_primary_v01_hauoli_north_native"
require_relative "alola_primary_v01_route2_center_hau"

module AlolaPrimaryV01Route2CenterHauProbe
  R=BlueAlolaV01Route2CenterHau
  G=AlolaPrimaryV01VerdantGalleryProbe
  A=BlueAlolaFirstHauPrimary
  H=AlolaPrimaryV01HauProbe
  N=AlolaHomeNative
  Y=AlolaPrimaryV01SchoolyardProbe
  FULL=AlolaPrimaryV01HauoliNorthProbe
  MARK="ALOLA_PRIMARY_V01_ROUTE2_CENTER_HAU_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_ROUTE2_CENTER_HAU_REOPEN_OK"

  def self.act(result)
    Y.action(R::ID,8,R::STAND,R::STAND,8)
    A.need(R.outcome==result,"Route 2 Hau expected #{result}, got #{R.outcome.inspect}")
  end

  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Route 2 Hau save outside QA")
    bytes=File.binread(slot)
    save=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(save),"Route 2 Hau predecessor invalid")
    SaveData.mark_values_as_unloaded
    Game.load(save)
    A.need(R.state && !File.exist?("Data/Map6012.rxdata"),"Route 2 Hau requires Recon and must leave Route 3 sealed")
    AlolaIkiSeamSaveBoundary.install!
    fence=File.join(profile,phase+"-fence")
    Dir.mkdir(fence)
    $player.autosave_steps=0
    $game_system.encounter_disabled=true
    items=R::INV.inventory
    lilliestate=BlueAlolaV01HauoliNorth.state
    lines=[]
    R.define_singleton_method(:say) { |line| lines << line }
    if phase=="route2_center_hau_v01"
      A.need(A.position==G::C && !R.state["gift"],"Route 2 Hau must start from the authentic gallery save")
      H.scene(fence) do
        G.leave
        File.readlines("Data/alola-primary-v01-route2-center-hau.csv",chomp:true).each do |row|
          d,x,y=row.split(",").map { |v| Integer(v) }
          N.step(d,[6011,x,y])
        end
        q=BlueAlolaV01Route2Recon::FIELD
        recon=$PokemonGlobal.instance_variable_get(q)
        begin
          $PokemonGlobal.instance_variable_set(q,nil)
          act(:unavailable)
          A.need(lines.empty? && R::INV.inventory==items,"Hau bypassed his story gate")
        ensure
          $PokemonGlobal.instance_variable_set(q,recon)
        end
        FULL.with_full_revive_pocket do |cap|
          act(:bag_full)
          A.need(!R.state["gift"] && $bag.quantity(R::ITEM)==cap,"Full bag consumed the Route 2 gift")
        end
        act(:granted)
        act(:already_given)
      end
      A.need(R.state["gift"] && lines.count { |l| l.include?("Roto Loto") }==1 &&
        R::INV.inventory==items.merge(R::ITEM=>items.fetch(R::ITEM,0)+R::COUNT),"Route 2 gift or Roto Loto tutorial repeated or missing")
      A.need(BlueAlolaV01HauoliNorth.state==lilliestate && File.binread(slot)==bytes && Dir.empty?(fence) &&
        Game.save("File A",safe:true),"Route 2 Hau wrote before the explicit save or changed Lillie's gift")
      marker=MARK
    else
      A.need(phase=="route2_center_hau_v01_cold" && A.position==R::STAND && R.state["gift"],"Route 2 gift did not persist")
      H.scene(fence) { act(:already_given) }
      A.need(R::INV.inventory==items && lines.empty? && BlueAlolaV01HauoliNorth.state==lilliestate &&
        File.binread(slot)==bytes && Dir.empty?(fence),"Route 2 Hau repeated dialogue/reward or wrote on reopen")
      marker=COLD
    end
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,6011,1].join(","))
    puts marker
  end
end
