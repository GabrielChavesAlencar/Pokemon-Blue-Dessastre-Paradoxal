# frozen_string_literal: true
require_relative "alola_primary_v01_festival_native"
require_relative "alola_primary_v01_lab_runtime"

module AlolaPrimaryV01LabProbe
  L=BlueAlolaPrimaryV01Lab
  H=BlueAlolaPrimaryHalaHandoff
  A=BlueAlolaFirstHauPrimary
  D=BlueAlolaPrimaryIkiPokedex
  N=AlolaHomeNative
  S=AlolaPrimaryV01HauProbe
  MARK="ALOLA_PRIMARY_V01_APPROVED_LAB_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_ROTOM_DEX_REOPEN_OK"
  ROUTE_IDS=[1,2,3,4,5,6,7,101,102].freeze

  def self.read(k); $PokemonGlobal.instance_variable_get(k); end

  def self.leg(tag)
    rows=File.readlines("Data/alola-primary-v01-lab-#{tag}.csv",chomp:true)
    A.need(!rows.empty? && rows.length<=145,"invalid lab walk #{tag}")
    rows.each do |line|
      d,m,x,y,f=line.split(",").map { |v| Integer(v) }
      N.step(d,[m,x,y])
      A.need(f==0 || $game_player.direction==f,"wrong lab arrival facing on #{tag}")
    end
  end

  def self.action(id,dir,from,to,face: nil)
    ids=from[0]==6010 ? ROUTE_IDS : [1,2]
    actor=$game_map.events.fetch(id)
    A.need(A.position==from && N.idle? && $game_map.events.keys.sort==ids,"wrong lab action approach #{id}")
    $game_player.turn_generic(dir)
    A.need($game_player.check_event_trigger_there([0]) && actor.starting,"lab action #{id} never started")
    deadline=System.uptime+18
    settled=0
    loop do
      Graphics.update
      ::Input.update
      $scene.update
      A.need(System.uptime<deadline,"lab event #{id} expected #{to.inspect}, got #{A.position.inspect}")
      settled=(A.position==to && N.idle?) ? settled+1 : 0
      break if settled>=3
    end
    A.need(!face || $game_player.direction==face,"wrong final lab facing")
  end

  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).downcase==saves.downcase && Dir.children(saves)==[File.basename(slot)],"bad lab save boundary")
    before=File.binread(slot)
    save=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(save),"invalid lab scratch slot")
    SaveData.mark_values_as_unloaded
    Game.load(save)
    dir=File.join(profile,phase+"-fence")
    Dir.mkdir(dir)
    AlolaIkiSeamSaveBoundary.install!
    lines=[]
    L.define_singleton_method(:announce) { |line| lines << line }
    kept_dex=$player.pokedex
    bag=H::REWARD.inventory
    A.need(D.owned_record? && bag[H::RING]==1 && !File.exist?("Data/Map6029.rxdata"),
      "missing real festival or basic Pokédex evidence")
    if phase=="lab_v01"
      A.need(A.position==[6000,17,2] && !read(L::P::FIELD) && !read(L::GUIDE_FIELD),"lab probe not starting at festival")
      S.scene(dir) do
        $player.autosave_steps=0
        $game_system.encounter_disabled=true
        leg("iki-to-home")
        leg("home-to-guide")
        ring=read(H::RING_FIELD)
        $PokemonGlobal.instance_variable_set(H::RING_FIELD,nil)
        action(7,6,L::GUIDE,L::GUIDE)
        A.need(L.outcome==:unavailable && !read(L::GUIDE_FIELD) && lines.empty?,"Lillie admitted player without ring")
        $PokemonGlobal.instance_variable_set(H::RING_FIELD,ring)
        action(7,6,L::GUIDE,L::GUIDE)
        A.need(L.outcome==:guided && L.guided?(L.context),"post-festival Lillie did not start lab visit")
        action(7,6,L::GUIDE,L::GUIDE)
        A.need(L.outcome==:already_guided && lines.size==1,"Lillie repeated the escort")
        leg("guide-to-door")
        [H::RING_FIELD,D::FIELD,L::GUIDE_FIELD].each do |field|
          old=read(field)
          $PokemonGlobal.instance_variable_set(field,nil)
          action(6,8,L::OUT,L::OUT)
          A.need([:locked,:wait_for_lillie].include?(L.outcome),"lab allowed entry without #{field}")
          $PokemonGlobal.instance_variable_set(field,old)
        end
        action(6,8,L::OUT,L::INSIDE,face:8)
        A.need(L.outcome==:allowed,"the guarded lab did not transfer")
        leg("to-kukui")
        snapshot=Marshal.dump([$player.party,kept_dex,$bag])
        action(2,8,L::KUKUI,L::KUKUI)
        A.need(L.outcome==:upgraded && L.upgraded? && lines.last(2)==L::LINES && lines.size==6,
          "Kukui did not activate the Rotom note")
        action(2,8,L::KUKUI,L::KUKUI)
        A.need(L.outcome==:already_upgraded && lines.size==6 && $player.pokedex.equal?(kept_dex) &&
          Marshal.dump([$player.party,kept_dex,$bag])==snapshot,"repeat changed party, bag or native Pokédex")
      end
      A.need(H::REWARD.inventory==bag && File.binread(slot)==before && Dir.empty?(dir) &&
        Game.save("File A",safe:true),"lab save left the isolated slot")
      marker=MARK
    else
      A.need(phase=="lab_v01_cold" && A.position==L::KUKUI && L.upgraded? && L.guided?(L.context),
        "cold lab slot missing Rotom or Lillie receipt")
      S.scene(dir) do
        action(2,8,L::KUKUI,L::KUKUI)
        A.need(L.outcome==:already_upgraded,"loaded Rotom upgrade replayed")
        leg("to-exit")
        action(1,2,[6031,10,13],L::OUT,face:2)
        leg("back-home")
      end
      A.need(lines.empty? && D.owned_record? && H::REWARD.inventory==bag && Dir.empty?(dir) &&
        File.binread(slot)==before,"cold return rewrote progress or replayed dialogue")
      marker=COLD
    end
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,A.position[0],1].join(","))
    puts marker
  end
end
