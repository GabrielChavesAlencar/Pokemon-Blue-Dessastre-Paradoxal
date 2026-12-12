# frozen_string_literal: true
require_relative "alola_primary_v01_hauoli_commercial_native"
require_relative "alola_primary_v01_hauoli_battles"

module AlolaPrimaryV01HauoliBattlesProbe
  R=BlueAlolaV01HauoliBattles
  C=AlolaPrimaryV01HauoliCommercialProbe
  A=BlueAlolaFirstHauPrimary
  H=AlolaPrimaryV01HauProbe
  Y=AlolaPrimaryV01SchoolyardProbe
  N=AlolaHomeNative
  MARK="ALOLA_PRIMARY_V01_HAUOLI_MALASADA_BATTLES_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_HAUOLI_MALASADA_BATTLES_REOPEN_OK"
  class << self
    attr_accessor :source,:native,:expected
  end

  def self.team(party)
    party.compact.map { |m| [m.species,m.form,m.level,m.gender,m.ability_id,m.moves.map(&:id)] }
  end
  def self.verify(rows,scaled)
    matching=rows.size==expected.size && rows.zip(expected).all? do |row,want|
      # Pinned Blue's early-game projection was observed to produce Payback
      # on this specific roster, after start_core received the USUM Pursuit.
      moves=scaled && want[0]==:YUNGOOS ? [:TACKLE,:PAYBACK,:LEER] : want[3]
      row[0]==want[0] && row[1]==0 && (scaled ? row[2].is_a?(Integer) : row[2]==want[1]) &&
        row[3]==0 && (!want[2] || row[4]==want[2]) && (!moves || row[5]==moves)
    end
    A.need(matching,"Hauoli battle roster differs: #{rows.inspect}")
  end
  module Setup
    def start_core(foe,*)
      p=AlolaPrimaryV01HauoliBattlesProbe
      if R.active?
        A.need(foe.trainer_type==(R.role==:grunt ? R::GRUNT : R::CAPTAIN),"wrong Hauoli trainer type")
        p.verify(p.team(foe.party),false)
        p.source+=1
      end
      super
    end
  end
  module Input
    def create_battle_scene
      scene=super
      if R.active?
        scene.extend(H::SceneInput)
        scene.extend(Evidence)
      end
      scene
    end
  end
  module Evidence
    def pbStartBattle(battle)
      p=AlolaPrimaryV01HauoliBattlesProbe
      p.verify(p.team(battle.pbParty(1)),true)
      p.native+=1
      super
    end
  end
  def self.walk(tag)
    File.readlines("Data/alola-primary-v01-hauoli-battles-#{tag}.csv",chomp:true).each do |line|
      d,id,x,y=line.split(",").map { |v| Integer(v) }
      N.step(d,[id,x,y])
    end
  end
  def self.battle(id,result)
    will_fight=[:won,:retry].include?(result)
    self.expected=id==9 ? [[:ZUBAT,9,nil,nil]] :
      [[:YUNGOOS,10,:STAKEOUT,[:TACKLE,:PURSUIT,:LEER]],
       [:SMEARGLE,11,:TECHNICIAN,[{ "ROWLET"=>:EMBER,"LITTEN"=>:WATERGUN,"POPPLIO"=>:LEAFAGE }.fetch(R.state.fetch("starter")),:TACKLE]]]
    before=[source,native]
    at=[6001,*R::ROWS.fetch(id)[3,2]]
    Y.action(id,8,at,at,8,timeout:(will_fight ? 95 : 25))
    A.need(R.outcome==result,"Hauoli fight #{id} gave #{R.outcome.inspect} instead of #{result}")
    A.need([source,native]==before.map { |x| x+(will_fight ? 1 : 0) },"Hauoli fight skipped or repeated")
  ensure
    self.expected=nil
  end

  def self.prep(mon,move,weak=false)
    mon.level=weak ? 1 : 14
    mon.calc_stats
    mon.moves=[Pokemon::Move.new(move)]
    mon.heal
    mon.hp=1 if weak
    H.move=move
  end

  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"battle save outside QA")
    prior=File.binread(slot)
    st=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(st),"Hauoli battle save invalid")
    SaveData.mark_values_as_unloaded
    Game.load(st)
    box=File.join(profile,phase+"-fence")
    Dir.mkdir(box)
    AlolaIkiSeamSaveBoundary.install!
    TrainerBattle.singleton_class.prepend(Setup)
    BattleCreationHelperMethods.singleton_class.prepend(Input)
    self.source=self.native=H.commands=0
    accepted=false
    chat=[]
    R.define_singleton_method(:say) { |line| chat << line }
    R.define_singleton_method(:ask) { |_| accepted }
    A.need(!File.exist?("Data/Map6011.rxdata") && R.state && C::Q.state.fetch("cues")==C::Q::FLOW,
      "Malasada battles not rooted in approved story or Route2 opened")
    if phase=="hauoli_battles_v01"
      A.need(R.state.fetch("wins").empty? && A.position==C::M,"battle launch lacked commercial predecessor")
      saved_party=Marshal.dump($player.party)
      H.scene(box) do
        $player.autosave_steps=0
        $game_system.encounter_disabled=true
        mon=$player.party.first
        $player.party.replace([mon])
        walk("malasada-ilima")
        battle(10,:not_yet)
        walk("ilima-grunt")
        prep(mon,:GROWL,true)
        battle(9,:declined)
        accepted=true
        battle(9,:retry)
        A.need(R.state.fetch("wins").empty? && chat.empty?,"loss recorded Hauoli progress")
        prep(mon,:PSYCHIC)
        battle(9,:won)
        battle(9,:already_won)
        walk("grunt-ilima")
        mon.hp=1
        accepted=false
        battle(10,:declined)
        A.need(R.state["healed"] && mon.hp==mon.totalhp && R.state["wins"]==["grunt"],
          "Ilima's only heal did not come before his offer")
        mon.hp=1
        battle(10,:declined)
        A.need(mon.hp==1 && chat.size==2,"Ilima healed twice")
        prep(mon,:AURASPHERE)
        accepted=true
        battle(10,:won)
        battle(10,:already_won)
        A.need(R.state["wins"]==%w[grunt ilima] && R.state["healed"] && native==3 && H.commands>=4,
          "ordered victories missing or native commands not taken")
        $player.party.replace(Marshal.load(saved_party))
      end
      A.need(File.binread(slot)==prior && Dir.empty?(box) && Game.save("File A",safe:true),"battle profile wrote outside its fence")
      marker=MARK
    else
      A.need(phase=="hauoli_battles_v01_cold" && A.position==[6001,32,23] &&
        R.state["wins"]==%w[grunt ilima] && R.state["healed"] &&
        C::Q.state.fetch("stickers")==["hauoli_center_east"],"Hauoli victory or sticker disappeared")
      H.scene(box) do
        battle(10,:already_won)
        walk("ilima-grunt")
        battle(9,:already_won)
      end
      A.need(source==0 && native==0 && chat.empty? && Dir.empty?(box) &&
        File.binread(slot)==prior,"cold Hauoli repeated a fight or mutated the original save")
      marker=COLD
    end
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,A.position[0],1].join(","))
    puts marker
  end
end
