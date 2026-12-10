# frozen_string_literal: true
require_relative "alola_route01_primary_stone_native"
require_relative "alola_route01_primary_hala_event"
require_relative "alola_route01_primary_festival_battle"
require_relative "alola_route01_primary_lab_door"
require_relative "alola_route01_primary_schoolyard"

module AlolaPrimaryHalaProbe
  HA=BlueAlolaFirstHauPrimary
  HALA=BlueAlolaPrimaryHalaHandoff
  REWARD=BlueAlolaPrimaryNebbyReward
  FESTIVAL=BlueAlolaPrimaryFestivalBattle
  MARK="ALOLA_PRIMARY_HALA_LIVE_OK"
  COLD="ALOLA_PRIMARY_HALA_COLD_OK"


  # This run proves the real PBS compiler and the data loaded by later Game.exe
  # processes. It never uses the stone probe's in-memory catalog substitute.
  module CompiledStone
    def ensure_catalog
      item_class = GameData::Item
      item = item_class.try_get(REWARD::STONE)
      if !item
        phase = ENV.fetch("BLUE_ALOLA_HOME6027_PHASE")
        HA.need(phase == "hau_rowlet", "compiled stone missing after reopening")
        source = File.expand_path(ENV.fetch("BLUE_ALOLA_ITEM_SOURCE"))
        target = "Data/items.dat"
        HA.need(File.file?(source) && File.basename(source) == "items_alola_route01.txt" &&
          File.file?(target), "missing authored PBS or compiled catalog")
        disk = File.binread(target)
        catalog = item_class::DATA.dup
        begin
          Compiler.compile_items(source)
          fragment = item_class::DATA.dup
          HA.need(fragment.keys == [REWARD::STONE], "unexpected entries in Alola PBS fragment")
          item_class::DATA.replace(catalog.merge(fragment))
          Compiler.validate_all_compiled_items
          item_class.save
          item_class.load
          original = item_class::DATA.reject { |id, _| id == REWARD::STONE }
          HA.need(Marshal.dump(original) == Marshal.dump(catalog), "existing compiled items changed")
          item = item_class.get(REWARD::STONE)
          puts "ALOLA_PRIMARY_STONE_PBS_COMPILED_OK"
        rescue Exception
          File.binwrite(target, disk)
          item_class::DATA.replace(catalog)
          raise
        end
      end
      HA.need(item.is_key_item? && item.pocket == item_class.get(:TOWNMAP).pocket &&
        item.real_name == "Pedra Cintilante", "the authorial compiled key item did not load")
      puts "ALOLA_PRIMARY_STONE_PBS_RELOADED_OK"
    end
  end

  module FestivalInputs
    def create_battle_scene
      scene=super
      scene.extend(AlolaPrimaryHauProbe::SimulatedInputs) if FESTIVAL.active?
      scene
    end
  end

  class << self
    attr_accessor :announcements

    def action(actor,expected)
      HALA.clear
      $game_player.turn_generic(6)
      HA.need($game_player.check_event_trigger_there([0]) && actor.starting,"Hala Action did not trigger")
      limit=System.uptime+12
      loop do
        Graphics.update
        Input.update
        $scene.update
        break if HALA.last_result && !actor.starting && !pbMapInterpreter.running?
        HA.need(System.uptime<limit,"Hala native interpreter timed out")
      end
      HA.need(HALA.last_result==expected && HA.position==HALA::PLACE && !$game_temp.player_transferring,
        "Hala result expected #{expected}, got #{HALA.last_result.inspect}")
    end

    def talk(saves,desired,try_loan: false)
      old=$scene
      scene=Scene_Map.new
      $scene=scene
      scene.send(:createSpritesets)
      Graphics.transition(0)
      HALA.define_singleton_method(:announce) do |line|
        HA.need([HALA::TEXT,HALA::FESTIVAL_TEXT,HALA::RING_TEXT].include?(line),"wrong Hala dialogue")
        AlolaPrimaryHalaProbe.announcements << line
      end
      self.announcements=[]
      answer=false
      prompts=0
      HALA.define_singleton_method(:confirm_loan) { prompts+=1; answer }
      AlolaIkiSeamSaveBoundary.with(AlolaIkiSeamSaveBoundary::Fence.new(saves)) do
        actor=$game_map.events[3]
        record=$PokemonGlobal.instance_variable_get(REWARD::FIELD)
        contents=Marshal.dump($bag)
        HA.need(actor && $game_map.events.keys.sort==[1,2,3,4,5,6] && HA.position==HALA::PLACE,"Iki handoff pose lost")
        before_state={unavailable: :new,reported: :received,festival_already_invited: :reported}.fetch(desired)
        earlier=$PokemonGlobal.instance_variable_get(HALA::FESTIVAL_FIELD)
        HA.need(REWARD.state==before_state,"unexpected state before report")
        action(actor,desired==:festival_already_invited ? :festival_loan_declined : desired)
        if desired==:reported
          current=$PokemonGlobal.instance_variable_get(REWARD::FIELD)
          HA.need(REWARD.state==:reported && current==record.merge("stage"=>"reported") &&
            announcements==[HALA::TEXT] && earlier.nil? &&
            $PokemonGlobal.instance_variable_get(HALA::FESTIVAL_FIELD).nil?,
            "report failed or issued the festival invitation too early")
          action(actor,:festival_invited)
          current_invite=$PokemonGlobal.instance_variable_get(HALA::FESTIVAL_FIELD)
          check_invitation(current,current_invite)
          action(actor,:festival_loan_declined)
          HA.need(prompts==1 && $PokemonGlobal.instance_variable_get(HALA::LOAN_FIELD).nil?,
            "declining changed the loan record")
          HA.need(announcements==[HALA::TEXT,HALA::FESTIVAL_TEXT] &&
            current.equal?($PokemonGlobal.instance_variable_get(REWARD::FIELD)) &&
            current_invite.equal?($PokemonGlobal.instance_variable_get(HALA::FESTIVAL_FIELD)),
            "repeated Action rewrote the invitation or report")
        else
          check_invitation(record,earlier) if desired==:festival_already_invited
          HA.need(REWARD.state==before_state && announcements.empty? &&
            record.equal?($PokemonGlobal.instance_variable_get(REWARD::FIELD)) &&
            earlier.equal?($PokemonGlobal.instance_variable_get(HALA::FESTIVAL_FIELD)),
            "cold or early Action changed a record")
          HA.need(earlier.nil?,"early Action issued invitation") if desired==:unavailable
        end
        HA.need(Marshal.dump($bag)==contents,"report altered the inventory")
        if try_loan
          HA.need(desired==:festival_already_invited && prompts==1 &&
            $PokemonGlobal.instance_variable_get(HALA::LOAN_FIELD).nil?,"loan ran before saved invitation")
          untouched=REWARD.inventory.reject { |id,_| id==REWARD::STONE }
          answer=true
          action(actor,:festival_lent)
          loan=$PokemonGlobal.instance_variable_get(HALA::LOAN_FIELD)
          HA.need(loan==earlier.merge("stage"=>"lent") && REWARD.inventory==untouched,
            "loan did not remove exactly the stone or preserve ownership")
          action(actor,:festival_already_lent)
          HA.need(prompts==2 && REWARD.inventory==untouched &&
            loan.equal?($PokemonGlobal.instance_variable_get(HALA::LOAN_FIELD)), "loan repeated")
        end
      end
    ensure
      scene.send(:disposeSpritesets) if scene
      $scene=old
    end

    def check_invitation(report,invitation)
      HA.need(invitation==report.slice("owner","edition","starter").merge(
        "key"=>AlolaIkiFestival::MATCH,"stage"=>"invited"), "wrong festival invitation owner")
    end

    def festival_action(saves,expected)
      old=$scene
      $scene=Scene_Map.new
      $scene.send(:createSpritesets)
      Graphics.transition(0)
      AlolaIkiSeamSaveBoundary.with(AlolaIkiSeamSaveBoundary::Fence.new(saves)) do
        actor=$game_map.events[5]
        FESTIVAL.clear
        $game_player.turn_generic(6)
        HA.need(actor && HA.position==FESTIVAL::PLACE &&
          $game_player.check_event_trigger_there([0]) && actor.starting,"festival Hau Action did not trigger")
        deadline=System.uptime+145
        loop do
          Graphics.update
          Input.update
          $scene.update
          HA.need(System.uptime<deadline,"festival battle timed out")
          break unless actor.starting || pbMapInterpreter.running?
        end
        HA.need(FESTIVAL.last_result==expected && HA.position==FESTIVAL::PLACE &&
          !$game_temp.player_transferring,"wrong festival action result: #{FESTIVAL.last_result.inspect}")
      end
    ensure
      $scene.send(:disposeSpritesets) if $scene.respond_to?(:disposeSpritesets,true)
      $scene=old
    end

    def festival_case(saves)
      # The already-proven centreline runs through the festival platform.
      rows=(3..9).map { |y| "2,6000,14,#{y}\n" }.join
      back=8.downto(2).map { |y| "8,6000,14,#{y}\n" }.join
      File.binwrite("Data/alola-primary-festival-go.csv",rows)
      File.binwrite("Data/alola-primary-festival-back.csv",back)
      AlolaHomeNative.physical_leg("alola-primary-festival-go.csv",saves)
      before=REWARD.inventory
      first=HA.receipt
      loan=$PokemonGlobal.instance_variable_get(HALA::LOAN_FIELD)
      accepted=false
      calls=0
      FESTIVAL.define_singleton_method(:ask) { calls+=1; accepted }
      festival_action(saves,:declined)
      HA.need(calls==1 && !$PokemonGlobal.instance_variable_get(FESTIVAL::FIELD),"decline minted a victory")
      probe=AlolaPrimaryHauProbe
      probe.commands=0
      probe.move=:WATERGUN
      mon=$player.party.first
      mon.level=50
      mon.calc_stats
      mon.moves=[Pokemon::Move.new(probe.move)]
      accepted=true
      festival_action(saves,:win)
      win=$PokemonGlobal.instance_variable_get(FESTIVAL::FIELD)
      HA.need(probe.commands>0 && win==loan.merge("stage"=>"won"),"festival win not owned by native battle")
      festival_action(saves,:already_won)
      HA.need(calls==2 && win.equal?($PokemonGlobal.instance_variable_get(FESTIVAL::FIELD)) &&
        first.equal?(HA.receipt) && REWARD.inventory==before,"festival replay changed ownership or items")
      AlolaHomeNative.physical_leg("alola-primary-festival-back.csv",saves)
      ring_case(saves,win,before)
    end

    def ring_case(saves,win,before)
      old=$scene
      $scene=Scene_Map.new
      $scene.send(:createSpritesets)
      Graphics.transition(0)
      before_lines=announcements.dup
      AlolaIkiSeamSaveBoundary.with(AlolaIkiSeamSaveBoundary::Fence.new(saves)) do
        actor=$game_map.events[3]
        HA.need(!$PokemonGlobal.instance_variable_get(HALA::RING_FIELD) && !before.key?(HALA::RING),
          "festival had a ring before the victory reward")
        action(actor,:festival_ring_delivered)
        record=$PokemonGlobal.instance_variable_get(HALA::RING_FIELD)
        action(actor,:festival_ring_claimed)
        HA.need(record==win.merge("stage"=>"ring_delivered") &&
          record.equal?($PokemonGlobal.instance_variable_get(HALA::RING_FIELD)) &&
          REWARD.inventory==before.merge(HALA::RING=>1) &&
          announcements==before_lines+[HALA::RING_TEXT],"ring did not persist in the same journal and bag")
      end
    ensure
      $scene.send(:disposeSpritesets) if $scene.respond_to?(:disposeSpritesets,true)
      $scene=old
    end

    def verify_ring_save(saves,slot)
      path=File.expand_path(SaveData.get_full_path("File B"))
      HA.need(File.dirname(path)==saves && path!=slot && !File.exist?(path),
        "festival save did not select a new disposable slot")
      original=File.binread(slot)
      records=[HALA::LOAN_FIELD,FESTIVAL::FIELD,HALA::RING_FIELD].to_h do |field|
        [field,$PokemonGlobal.instance_variable_get(field)]
      end
      bag=REWARD.inventory
      position=HA.position
      HA.need(bag[HALA::RING]==1 && bag.fetch(REWARD::STONE,0)==0 &&
        records.values.none?(&:nil?), "missing state before second-slot save")
      HA.need(Game.save("File B",safe:true) && File.file?(path),"festival second-slot save failed")
      data=SaveData.read_from_file(path)
      HA.need(SaveData.valid?(data),"festival second-slot file invalid")
      SaveData.mark_values_as_unloaded
      Game.load(data)
      HA.need(records.all? { |field,value| $PokemonGlobal.instance_variable_get(field)==value } &&
        REWARD.inventory==bag && HA.position==position && File.binread(slot)==original,
        "festival reloaded save lost ownership, bag or position")
      File.delete(path)
    end

    def lab_transfer_action(actor,direction,target)
      $game_player.turn_generic(direction)
      HA.need(actor && $game_player.check_event_trigger_there([0]) && actor.starting,
        "Action did not reach the owned lab door")
      deadline=System.uptime+15
      loop do
        Graphics.update
        Input.update
        $scene.update
        HA.need(System.uptime<deadline,"native lab door timed out")
        break unless actor.starting || pbMapInterpreter.running? || $game_temp.player_transferring
      end
      HA.need(HA.position==target,"native lab door landed at #{HA.position.inspect}, expected #{target.inspect}")
    end

    def kukui_case(saves,expected)
      dex_event=BlueAlolaPrimaryIkiPokedex
      HA.need(HA.position==HALA::PLACE,"Kukui walk did not start at Iki landing")
      File.binwrite("Data/alola-primary-iki-kukui-go.csv","2,6000,14,3\n6,6000,15,3\n")
      File.binwrite("Data/alola-primary-iki-kukui-back.csv","4,6000,14,3\n8,6000,14,2\n")
      AlolaHomeNative.physical_leg("alola-primary-iki-kukui-go.csv",saves)
      old=$scene
      $scene=Scene_Map.new
      $scene.send(:createSpritesets)
      Graphics.transition(0)
      actor=$game_map.events[6]
      dex=$player.pokedex
      before=[Marshal.dump(dex),Marshal.dump($bag),Marshal.dump($player.party)]
      grant=$PokemonGlobal.instance_variable_get(dex_event::FIELD)
      calls=[]
      dex_event.define_singleton_method(:announce) { |line| calls << line }
      AlolaIkiSeamSaveBoundary.with(AlolaIkiSeamSaveBoundary::Fence.new(saves)) do
        dex_event.clear
        lab_transfer_action(actor,6,dex_event::PLACE)
        HA.need(dex_event.last_result==expected,"unexpected Kukui result: #{dex_event.last_result.inspect}")
        current=$PokemonGlobal.instance_variable_get(dex_event::FIELD)
        if expected==:received
          HA.need(grant.nil? && current==dex_event.eligible_record && $player.has_pokedex==true,
            "native Pokédex handoff missing")
          dex_event.clear
          lab_transfer_action(actor,6,dex_event::PLACE)
          HA.need(dex_event.last_result==:already_received &&
            current.equal?($PokemonGlobal.instance_variable_get(dex_event::FIELD)),
            "duplicate action rewrote the Pokédex handoff")
        else
          HA.need(current.equal?(grant) && $player.has_pokedex==(expected==:already_received),
            "early or repeated action changed the Pokédex flag or receipt")
        end
        HA.need(calls==(expected==:received ? [dex_event::TEXT] : []) &&
          dex.equal?($player.pokedex) && before==[Marshal.dump(dex),Marshal.dump($bag),Marshal.dump($player.party)],
          "Kukui duplicated dialogue or changed the Pokédex history, bag, or party")
      end
      $scene.send(:disposeSpritesets)
      $scene=old
      AlolaHomeNative.physical_leg("alola-primary-iki-kukui-back.csv",saves)
      HA.need(HA.position==HALA::PLACE,"Kukui walk did not return to Iki landing")
    ensure
      if old && !$scene.equal?(old)
        $scene.send(:disposeSpritesets) if $scene.respond_to?(:disposeSpritesets,true)
        $scene=old
      end
    end

    def observe_native_dex(point)
      player=$player
      journey=$PokemonGlobal.instance_variable_get(AlolaStarterEvent::JOURNEY)
      HA.need(journey.is_a?(Hash) && journey["trainer"]==player.id &&
        player.respond_to?(:pokedex) && player.respond_to?(:has_pokedex),
        "native player Pokédex API or journey absent")
      dex=player.pokedex
      owned=player.has_pokedex
      HA.need(dex.is_a?(Player::Pokedex) && (owned.equal?(true) || owned.equal?(false)),
        "unexpected native Pokédex representation")
      profile=File.expand_path(ENV.fetch("BLUE_ALOLA_HOME6027_PROFILE"))
      name="native-dex-#{cold? ? 'cold' : 'warm'}.csv"
      menu=false
      MenuHandlers.each_available(:pause_menu) { |option,_hash,_name| menu=true if option==:pokedex }
      File.open(File.join(profile,name),"ab") { |io| io.puts("#{point},#{owned},#{menu}") }
    end

    def rotom_case(saves)
      story=BlueAlolaPrimaryLabStory
      old=$scene
      $scene=Scene_Map.new
      $scene.send(:createSpritesets)
      Graphics.transition(0)
      actor=$game_map.events[2]
      lines=[]
      story.define_singleton_method(:announce) { |line| lines << line }
      core=[$player.pokedex,$bag,$player.party]
      before=Marshal.dump(core)
      HA.need($bag.quantity(REWARD::STONE)==0 && REWARD.state==:invalid &&
        BlueAlolaPrimaryIkiPokedex.eligible_record.nil? && story.state[:native_dex]==true,
        "proved Iki Pokédex must survive the spent Sparkling Stone")
      HA.need(!story.upgraded? && story.interact==:unavailable &&
        !$PokemonGlobal.instance_variable_get(story::FIELD) && lines.empty?,
        "Rotom upgrade was preloaded or ran without an actual Event Action")
      AlolaIkiSeamSaveBoundary.with(AlolaIkiSeamSaveBoundary::Fence.new(saves)) do
        story.clear
        lab_transfer_action(actor,8,story::APPROACH)
        record=$PokemonGlobal.instance_variable_get(story::FIELD)
        HA.need(story.last_result==:upgraded && story.upgraded? &&
          record["stage"]=="upgraded" && lines==story::LINES,
          "Kukui did not update the owned Pokédex exactly once (#{story.last_result.inspect}, lines=#{lines.size})")
        story.clear
        lab_transfer_action(actor,8,story::APPROACH)
        HA.need(story.last_result==:already_upgraded && lines==story::LINES &&
          record.equal?($PokemonGlobal.instance_variable_get(story::FIELD)),
          "repeated Kukui Action rewrote the upgrade")
      end
      HA.need($player.pokedex.equal?(core[0]) && $bag.equal?(core[1]) &&
        before==Marshal.dump([$player.pokedex,$bag,$player.party]),
        "Rotom scene changed Pokédex history, bag, or party")
    ensure
      if old && !$scene.equal?(old)
        $scene.send(:disposeSpritesets) if $scene.respond_to?(:disposeSpritesets,true)
        $scene=old
      end
    end

    def verify_rotom_save(saves,slot)
      story=BlueAlolaPrimaryLabStory
      output=File.expand_path(SaveData.get_full_path("File B"))
      HA.need(File.dirname(output)==saves && output!=slot && !File.exist?(output),
        "Rotom test can write only to its new disposable slot")
      record=$PokemonGlobal.instance_variable_get(story::FIELD)
      bag=Marshal.dump($bag)
      original=File.binread(slot)
      place=HA.position
      HA.need(story.upgraded? && Game.save("File B",safe:true) && File.file?(output),
        "Rotom upgrade did not save")
      save=SaveData.read_from_file(output)
      HA.need(SaveData.valid?(save),"Rotom test save invalid")
      SaveData.mark_values_as_unloaded
      Game.load(save)
      HA.need(story.upgraded? && $PokemonGlobal.instance_variable_get(story::FIELD)==record &&
        $player.has_pokedex==true && Marshal.dump($bag)==bag && HA.position==place &&
        File.binread(slot)==original && BlueAlolaPrimarySchoolyard.anchored?,
        "Rotom upgrade did not reload, or another map, bag or original save changed")
      File.delete(output)
      profile=ENV.fetch("BLUE_ALOLA_HOME6027_PROFILE")
      File.binwrite(File.join(profile,"native-rotom.txt"),"upgraded_once,reloaded,building_closed\n")
    end

    def in_lab_walk(saves)
      # Movement is exercised on the real staged interior, not a teleport
      # to a fabricated NPC or another floor.
      go=12.downto(8).map { |y| "8,6031,10,#{y}\n" }.join
      back=(9..13).map { |y| "2,6031,10,#{y}\n" }.join
      File.binwrite("Data/alola-primary-lab-inside-go.csv",go)
      File.binwrite("Data/alola-primary-lab-inside-back.csv",back)
      AlolaHomeNative.physical_leg("alola-primary-lab-inside-go.csv",saves)
      HA.need(HA.position==[6031,10,8] && $game_map.events.keys.sort==[1,2],
        "lab meeting approach or interior doors changed")
      observe_native_dex(:kukui_approach)
      rotom_case(saves)
      AlolaHomeNative.physical_leg("alola-primary-lab-inside-back.csv",saves)
    end

    def lab_case(saves,result)
      door=BlueAlolaPrimaryLabDoor
      player=$player
      steps=player.autosave_steps
      player.autosave_steps=0
      HA.need(HA.position==HA::SITE && File.file?("Data/Map6031.rxdata") &&
        BlueAlolaPrimarySchoolyard.anchored?,"only the owned lab and sealed yard may be mounted")
      AlolaHomeNative.physical_leg("alola-primary-lab-to.csv",saves)
      old=$scene
      $scene=Scene_Map.new
      $scene.send(:createSpritesets)
      Graphics.transition(0)
      before=Marshal.dump($bag)
      calls=0
      door.define_singleton_method(:announce) { |_line| calls+=1 }
      enter=result==:entering
      AlolaIkiSeamSaveBoundary.with(AlolaIkiSeamSaveBoundary::Fence.new(saves)) do
        door.clear
        HA.need(!$game_player.passable?(53,55,8),"lab facade bypasses its owned Action")
        $game_player.move_generic(8,true)
        HA.need(HA.position==[6010,53,55],"walking opened the gate")
        lab_transfer_action($game_map.events[5],8,enter ? [6031,10,13] : [6010,53,55])
        HA.need(door.last_result==result && calls==(enter ? 0 : 1),"wrong lab admission result")
      end
      $scene.send(:disposeSpritesets)
      $scene=old
      if enter
        in_lab_walk(saves)
        $scene=Scene_Map.new
        $scene.send(:createSpritesets)
        Graphics.transition(0)
        AlolaIkiSeamSaveBoundary.with(AlolaIkiSeamSaveBoundary::Fence.new(saves)) do
          lab_transfer_action($game_map.events[1],2,[6010,53,55])
        end
        $scene.send(:disposeSpritesets)
        $scene=old
      end
      HA.need(Marshal.dump($bag)==before,"lab round trip changed the bag")
      AlolaHomeNative.physical_leg("alola-primary-lab-back.csv",saves)
      HA.need(HA.position==HA::SITE,"lab walk did not return")
    ensure
      if old && !$scene.equal?(old)
        $scene.send(:disposeSpritesets) if $scene.respond_to?(:disposeSpritesets,true)
        $scene=old
      end
      player.autosave_steps=steps if player && steps.is_a?(Integer)
    end

    # The stock Auto Multi Save step handler is active throughout these walks.
    # Start each bounded QA leg at zero; keep the write fence and restore the
    # saved counter in schoolyard_case. No native step handlers are removed.
    def school_physical_leg(file,saves)
      length=File.foreach("Data/#{file}").count
      HA.need(length.between?(1,200),"invalid length for fenced school leg #{file}: #{length}")
      $player.autosave_steps=0
      AlolaHomeNative.physical_leg(file,saves)
    end

    def school_side_case(saves)
      yard=BlueAlolaPrimarySchoolyard
      HA.need(HA.position==[6030,17,11],"incorrect approach before side entrance")
      school_physical_leg("alola-primary-school-side-to.csv",saves)
      old=$scene
      $scene=Scene_Map.new
      $scene.send(:createSpritesets)
      Graphics.transition(0)
      AlolaIkiSeamSaveBoundary.with(AlolaIkiSeamSaveBoundary::Fence.new(saves)) do
        HA.need(HA.position==yard::SIDE_PLACE && !yard.side_allowed?,
          "lateral entrance was callable outside native Event Action")
        lab_transfer_action($game_map.events[2],6,yard::INSIDE)
      end
      $scene.send(:disposeSpritesets)
      $scene=old
      school_physical_leg("alola-primary-school-mia-to.csv",saves)
      HA.need(HA.position==[6030,11,38] && !$game_map.events.values.any? { |actor| actor.x==11 && actor.y==37 },
        "Mia approach failed or an unapproved battle was installed")
      school_physical_leg("alola-primary-school-stair-to.csv",saves)
      HA.need(HA.position==[6030,26,45] && !$game_player.passable?(26,45,8),
        "upstairs opened before the school announcement")
      school_physical_leg("alola-primary-school-first-front-to.csv",saves)
      HA.need(HA.position==[6030,19,51] && !$game_player.passable?(19,51,2),
        "the front exit opened before the school announcement")
      school_physical_leg("alola-primary-school-first-back.csv",saves)
      $scene=Scene_Map.new
      $scene.send(:createSpritesets)
      Graphics.transition(0)
      AlolaIkiSeamSaveBoundary.with(AlolaIkiSeamSaveBoundary::Fence.new(saves)) do
        lab_transfer_action($game_map.events[3],4,yard::SIDE_PLACE)
      end
      $scene.send(:disposeSpritesets)
      $scene=old
      school_physical_leg("alola-primary-school-side-back.csv",saves)
      HA.need(HA.position==[6030,17,11],"side exit did not return to the same yard")
      profile=ENV.fetch("BLUE_ALOLA_HOME6027_PROFILE")
      File.binwrite(File.join(profile,"native-school-side.txt"),"side_roundtrip,mia_approach,front_closed,stairs_closed\n")
    ensure
      if old && !$scene.equal?(old)
        $scene.send(:disposeSpritesets) if $scene.respond_to?(:disposeSpritesets,true)
        $scene=old
      end
    end

    def schoolyard_case(saves,ready)
      yard=BlueAlolaPrimarySchoolyard
      player=$player
      steps=player.autosave_steps
      player.autosave_steps=0
      HA.need(HA.position==HA::SITE && yard.anchored? &&
        BlueAlolaPrimaryLabStory.upgraded? == ready,"invalid saved state before yard probe")
      school_physical_leg("alola-primary-yard-to.csv",saves)
      old=$scene
      $scene=Scene_Map.new
      $scene.send(:createSpritesets)
      Graphics.transition(0)
      before=Marshal.dump($bag)
      receipt=$PokemonGlobal.instance_variable_get(BlueAlolaPrimaryLabStory::FIELD)
      calls=[]
      yard.define_singleton_method(:announce) { |line| calls << line }
      AlolaIkiSeamSaveBoundary.with(AlolaIkiSeamSaveBoundary::Fence.new(saves)) do
        yard.clear
        HA.need(!$game_player.passable?(14,45,8),"the school facade bypasses Action")
        $game_player.move_generic(8,true)
        HA.need(HA.position==yard::APPROACH,"walking opened the school before Action")
        lab_transfer_action($game_map.events[6],8,ready ? yard::LANDING : yard::APPROACH)
        HA.need(yard.last_result==(ready ? :entering : :locked_for_rotom) &&
          calls.size==(ready ? 0 : 1),"school did not honor the Rotom receipt")
      end
      $scene.send(:disposeSpritesets)
      $scene=old
      if ready
        to=26.downto(11).map { |y| "8,6030,17,#{y}\n" }.join
        back=(12..27).map { |y| "2,6030,17,#{y}\n" }.join
        File.binwrite("Data/alola-primary-yard-inside-go.csv",to)
        File.binwrite("Data/alola-primary-yard-inside-back.csv",back)
        school_physical_leg("alola-primary-yard-inside-go.csv",saves)
        HA.need(HA.position==[6030,17,11] && !$game_player.passable?(17,11,8) &&
          $game_map.events.keys.sort==[1,2,3] && [$game_map.width,$game_map.height]==[36,77] &&
          $game_map.tileset_name=="Alola_QA_6030_Outside_Interior",
          "school building opened, yard path was lost, or private texture not loaded")
        $game_player.turn_generic(8)
        HA.need(!$game_player.check_event_trigger_there([0]),"unowned building Action was allowed")
        school_side_case(saves)
        school_physical_leg("alola-primary-yard-inside-back.csv",saves)
        $scene=Scene_Map.new
        $scene.send(:createSpritesets)
        Graphics.transition(0)
        AlolaIkiSeamSaveBoundary.with(AlolaIkiSeamSaveBoundary::Fence.new(saves)) do
          lab_transfer_action($game_map.events[1],2,yard::APPROACH)
        end
        $scene.send(:disposeSpritesets)
        $scene=old
      end
      HA.need(Marshal.dump($bag)==before &&
        $PokemonGlobal.instance_variable_get(BlueAlolaPrimaryLabStory::FIELD).equal?(receipt),
        "schoolyard travel changed the bag or Rotom progress")
      school_physical_leg("alola-primary-yard-back.csv",saves)
      HA.need(HA.position==HA::SITE && Dir.empty?(saves),"yard proof did not return or wrote a save")
      profile=ENV.fetch("BLUE_ALOLA_HOME6027_PROFILE")
      File.binwrite(File.join(profile,ready ? "native-yard-open.txt" : "native-yard-locked.txt"),
        ready ? "roundtrip,building_closed\n" : "denied_without_rotom\n")
    ensure
      if old && !$scene.equal?(old)
        $scene.send(:disposeSpritesets) if $scene.respond_to?(:disposeSpritesets,true)
        $scene=old
      end
      player.autosave_steps=steps if player && steps.is_a?(Integer)
    end

    def cold?; ENV.fetch("BLUE_ALOLA_HOME6027_PHASE").start_with?("haucold_"); end
  end

  module Iki
    def town_ids; [1,2,3,4,5,6]; end
    def before_mahalo_walk(saves)
      AlolaHomeNative.physical_leg("alola-primary-mahalo-hala_north.csv",saves)
      AlolaPrimaryHalaProbe.kukui_case(saves,AlolaPrimaryHalaProbe.cold? ? :already_received : :unavailable)
      AlolaPrimaryHalaProbe.observe_native_dex(:before_mahalo)
      AlolaPrimaryHalaProbe.talk(saves,AlolaPrimaryHalaProbe.cold? ? :festival_already_invited : :unavailable)
    end
    def after_mahalo_walk(saves)
      AlolaPrimaryHalaProbe.talk(saves,AlolaPrimaryHalaProbe.cold? ? :festival_already_invited : :reported,
        try_loan: AlolaPrimaryHalaProbe.cold?)
      AlolaPrimaryHalaProbe.kukui_case(saves,:received) unless AlolaPrimaryHalaProbe.cold?
      AlolaPrimaryHalaProbe.observe_native_dex(:after_rescue_report)
      AlolaPrimaryHalaProbe.festival_case(saves) if AlolaPrimaryHalaProbe.cold?
      AlolaHomeNative.physical_leg("alola-primary-mahalo-hala_south.csv",saves)
    end
  end

  module Stone
    def cold_reward_state; :reported; end
  end

  module Marks
    def route_event_ids; [1,2,3,4,5,6]; end
    def win_marker; AlolaPrimaryHalaProbe::MARK; end
    def cold_marker; AlolaPrimaryHalaProbe::COLD; end
    def play(saves,slot,*args)
      super
      fence=File.join(File.dirname(saves),"lab_fence")
      Dir.mkdir(fence)
      AlolaPrimaryHalaProbe.lab_case(fence,:locked_for_festival)
      HA.need(Dir.empty?(fence),"early lab check saved unexpectedly")
    end
    def cold(saves,slot,*args)
      super
      AlolaPrimaryHalaProbe.verify_ring_save(saves,slot)
      fence=File.join(File.dirname(saves),"lab_fence_cold")
      Dir.mkdir(fence)
      AlolaPrimaryHalaProbe.schoolyard_case(fence,false)
      AlolaPrimaryHalaProbe.lab_case(fence,:entering)
      HA.need(Dir.empty?(fence),"post-festival lab check saved unexpectedly")
      AlolaPrimaryHalaProbe.verify_rotom_save(saves,slot)
      AlolaPrimaryHalaProbe.schoolyard_case(fence,true)
    end
  end
end

AlolaPrimaryNebbyRewardProbe.singleton_class.prepend(AlolaPrimaryHalaProbe::CompiledStone)
AlolaPrimaryIkiProbe.singleton_class.prepend(AlolaPrimaryHalaProbe::Iki)
AlolaPrimaryNebbyProbe.singleton_class.prepend(AlolaPrimaryHalaProbe::Stone)
AlolaPrimaryHauProbe.singleton_class.prepend(AlolaPrimaryHalaProbe::Marks)

BattleCreationHelperMethods.singleton_class.prepend(AlolaPrimaryHalaProbe::FestivalInputs)
