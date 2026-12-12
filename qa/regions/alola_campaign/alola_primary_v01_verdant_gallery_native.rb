# frozen_string_literal: true
require_relative "alola_primary_v01_route2_recon_native"
require_relative "alola_primary_v01_verdant_gallery"

module AlolaPrimaryV01VerdantGalleryProbe
  G=BlueAlolaV01VerdantGallery
  Q=BlueAlolaV01Route2Recon
  R=AlolaPrimaryV01Route2ReconProbe
  A=BlueAlolaFirstHauPrimary
  H=AlolaPrimaryV01HauProbe
  N=AlolaHomeNative
  Y=AlolaPrimaryV01SchoolyardProbe
  INV=BlueAlolaPrimaryHalaHandoff::REWARD
  C=[6032,*G::V_STAND].freeze
  P=[6011,*G::R_STAND].freeze
  FRONT=[6032,20,5].freeze
  MARK="ALOLA_PRIMARY_V01_VERDANT_GALLERY_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_VERDANT_GALLERY_REOPEN_OK"
  def self.walk(tag)
    File.readlines("Data/alola-primary-v01-verdant-gallery-#{tag}.csv",chomp:true).each do |row|
      d,id,x,y=row.split(",").map { |v| Integer(v) }
      N.step(d,[id,x,y])
    end
  end
  def self.enter
    Y.action(25,2,P,C,8)
    map=load_data("Data/Map6032.rxdata")
    A.need([map.width,map.height]==[36,29] && map.events.keys==[1] &&
      map.encounter_list.empty? && !$PokemonGlobal.surfing,"wrong gallery or trial/Totem installed early")
  end
  def self.leave
    Y.action(1,2,C,P,8)
  end
  def self.party_signature
    $player.party.map { |m|
      [m.personalID,m.species,m.form,m.level,m.exp,m.hp,m.totalhp,m.status,m.item_id,
       m.moves.map { |move| [move.id,move.pp] }]
    }
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"gallery fixture outside QA")
    bytes=File.binread(slot)
    save=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(save),"invalid gallery predecessor")
    SaveData.mark_values_as_unloaded
    Game.load(save)
    A.need(G.ready?,"gallery requires authentic Recon and Route 3 sealed")
    AlolaIkiSeamSaveBoundary.install!
    fence=File.join(profile,phase+"-fence")
    Dir.mkdir(fence)
    $player.autosave_steps=0
    $game_system.encounter_disabled=true
    items=INV.inventory
    party=party_signature
    if phase=="verdant_gallery_v01"
      A.need(A.position==R::NORTH && $game_map.events.keys.sort==[1,20,21,22,23,24,25],"wrong gallery approach fixture")
      H.scene(fence) do
        walk("route-out")
        seen=$PokemonGlobal.instance_variable_get(Q::FIELD)
        $PokemonGlobal.instance_variable_set(Q::FIELD,nil)
        Y.action(25,2,P,P,2)
        $PokemonGlobal.instance_variable_set(Q::FIELD,seen)
        enter
        walk("gallery-den")
        A.need(A.position==[6032,7,9],"approved den not reached")
        walk("gallery-crossing")
        A.need(A.position==[6032,17,14],"dry crossing approach not reached")
        walk("gallery-front")
        A.need(A.position==FRONT && $game_map.events.keys==[1],"Totem chamber opened ahead of its own stage")
        walk("gallery-back")
        leave
        enter
      end
      A.need(A.position==C && G.ready?,"gallery ended outside its approved arrival or lost story")
      A.need(INV.inventory==items,"gallery unexpectedly changed inventory")
      # Walking can legitimately update happiness; assert combat state, not deep
      # serialized cache/step fields of the same unmodified roster.
      A.need(party_signature==party,"gallery unexpectedly changed team identity or combat state")
      A.need(Dir.empty?(fence) && File.binread(slot)==bytes,"gallery wrote the fixture before explicit save")
      A.need(Game.save("File A",safe:true),"gallery explicit save failed")
      marker=MARK
    else
      A.need(phase=="verdant_gallery_v01_cold" && A.position==C && $game_player.direction==8,"reopen not inside approved gallery")
      H.scene(fence) do
        leave
        enter
        leave
      end
      A.need(A.position==P && G.ready?,"gallery cold transfer ended outside its approved return or lost story")
      A.need(INV.inventory==items && party_signature==party,"gallery cold revisit changed inventory or combat state")
      A.need(Dir.empty?(fence) && File.binread(slot)==bytes,"gallery cold transfer wrote the read-only fixture")
      marker=COLD
    end
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,6011,1].join(","))
    puts marker
  end
end
