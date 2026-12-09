# Resumes the actual Verdant/Recon scene. No Game.start_new, setup or moveto.
require_relative "alola_meadow_nebby_return_native"
require_relative "alola_route03_hau_native"
require_relative "alola_route03_kukui_native"
require_relative "alola_hala_iki_trial_native"
require_relative "alola_hala_reward_set_native"
require_relative "alola_tauros_charge_native"

module AlolaVerdantHalaJoinedQA
  MARK="ALOLA_AL01BQ_NATIVE_REAL_VERDANT_TO_HALA_OK"
  MEADOW_WEST=[6036,1,16].freeze
  MEADOW_EAST=[6036,40,14].freeze
  R03_MOUTH=[6012,35,1].freeze
  R03_SOUTH=[6012,35,27].freeze
  R01_ARRIVAL=[6010,16,1].freeze
  IKI_GATE=[6010,7,1].freeze
  IKI_ARRIVAL=[6000,14,25].freeze
  PLATFORM=[6000,14,9].freeze

  class Witness
    def initialize(scene,return_proof,live_verdant,starter)
      @scene=scene
      @native_joined_verdant=true
      @factory=$map_factory
      @return_proof=return_proof
      @recon_owner=live_verdant
      @starter=starter
      @hala_challenger=return_proof.challenger
      @edition=return_proof.edition
      need(return_proof.is_a?(AlolaVerdantSeawardQA::Receipt) &&
        return_proof.verdant.equal?(live_verdant) && return_proof.starter.equal?(starter) &&
        $player.party.first.equal?(starter) &&
        AlolaRoute03HauQA::PICKS.fetch(@hala_challenger)==starter.species,
        "native Verdant, Recon and selected starter must belong to this session")
      @hala_real_verdant=live_verdant
      @meadow_results={}
      @meadow_denied=Hash.new(0)
      @meadow_return=true
      @hau_results={}
      @hau_denied=Hash.new(0)
      @hau_victories={}
      @kukui_invites={}
      @kukui_denied=Hash.new(0)
      @native_links=@moves=0
    end

    def need(ok,msg); AlolaVerdantDenProbe.need(ok,"joined Hala: #{msg}"); end
    def position; AlolaVerdantDenProbe.position; end
    def still?; $scene.equal?(@scene) && $map_factory.equal?(@factory) && AlolaVerdantDenProbe.quiet?; end
    def settle(target)
      deadline=System.uptime+16
      stable=0
      while stable<3
        Graphics.update
        Input.update
        @scene.update
        stable=position==target && still? ? stable+1 : 0
        need(System.uptime<deadline,"native joined contact did not settle")
      end
    end

    def walk(d,goal)
      current=position
      dx,dy={2=>[0,1],4=>[-1,0],6=>[1,0],8=>[0,-1]}.fetch(d)
      need([current.first,current[1]+dx,current[2]+dy]==goal,"joined step was not local")
      AlolaVerdantDenProbe.door_step(d,goal,@scene)
      @moves+=1
    end
    def cross(from,face,d,to,arrive)
      need(position==from && still? && $game_map.events.empty?,"wrong joined portal")
      AlolaVerdantDenProbe.door_step(d,from,@scene,false)
      AlolaVerdantDenProbe.cross(from,face,d,to,arrive,@scene)
      @native_links+=1
    end
    def after_iki_platform; end
    def iki_chain_progress_preserved?(baseline); recon_progress==baseline; end
    def recon_progress
      [Marshal.dump($bag),$player.money,$player.badges.dup,Marshal.dump($game_switches),
       Marshal.dump($game_self_switches),Marshal.dump($PokemonGlobal.blue_story_wins)]
    end

    def reunion
      name=@hala_challenger
      need(position==MEADOW_WEST && still? && @return_proof.verdant.equal?(@recon_owner),
        "Lillie cannot meet you without physical return")
      receipt=AlolaMeadowNebbyReturnQA::Receipt.new(@recon_owner,name,1).freeze
      @recon_tickets={name=>receipt}
      with_meadow_pair do |actor|
        meadow_press(actor,name,receipt.dup.freeze,:forged)
        meadow_press(actor,name,receipt,:granted)
        meadow_press(actor,name,receipt,:repeat)
      end
      need(@meadow_results.keys==[name] && @meadow_denied=={forged:1,repeat:1},
        "Lillie accepted the wrong return")
    end

    def persisted_progress
      need(@verdant_qa.equal?(@recon_owner) && @hala_results==[2,1] && @hala_awards==1 &&
        owned_ride?(@hala_ride) && @hala_stamp.island==:melemele && @tauros_breaks==1 &&
        !@tauros && !@tauros_charge && position==PLATFORM,"unfinished campaign cannot produce saved progress")
      journey=$PokemonGlobal.instance_variable_get(AlolaStarterEvent::JOURNEY)
      AlolaMelemeleSaveQA.record(@edition,@starter.species,journey).freeze
    end

    def grand_trial(nonce,saves)
      name=@hala_challenger
      cross(MEADOW_EAST,[41,14],6,R03_MOUTH,2)
      @hau_after_meadow=true
      contact=@meadow_results.fetch(name)
      with_hau do |actor|
        hau_press(actor,name,contact.dup.freeze,:forged)
        hau_press(actor,name,contact,:won)
        hau_press(actor,name,contact,:repeat)
      end
      result=@hau_victories.fetch(name)
      with_kukui do |actor|
        kukui_press(actor,name,result.dup.freeze,:forged)
        kukui_press(actor,name,result,:granted)
        kukui_press(actor,name,result,:repeat)
      end
      invite=@kukui_invites.fetch(name)
      need(invite.owner.equal?(@recon_owner) && invite.goal==:iki &&
        @hau_results.keys==[name] && @hau_denied=={forged:1,repeat:1} &&
        @kukui_denied=={forged:1,repeat:1},"native Hau or Kukui receipt chain broke")
      (2..27).each { |y| walk(2,[6012,35,y]) }
      cross(R03_SOUTH,[35,28],2,R01_ARRIVAL,2)
      @bridge_ticket_used=true
      15.downto(7) { |x| walk(4,[6010,x,1]) }
      cross(IKI_GATE,[7,0],8,IKI_ARRIVAL,8)
      24.downto(9) { |y| walk(8,[6000,14,y]) }
      baseline=recon_progress
      after_iki_platform
      need(position==PLATFORM && @hala_results==[2,1] && @hala_awards==1 &&
        @verdant_qa.equal?(@recon_owner) && $player.party.first.equal?(@starter) &&
        @native_links==3 && @moves==53 && @tauros_breaks==1 && Dir.empty?(saves) &&
        iki_chain_progress_preserved?(baseline) && $bag.quantity(:NORMALIUMZ)==1,
        "real prerequisite, same starter, Hala, Tauros or bag is not intact")
      File.binwrite("Data/alola-real-verdant-hala-#{@edition.downcase}.txt",
        [nonce,MARK,@edition,@starter.species,name,*@hala_results,$bag.quantity(:FIGHTINIUMZ),
         $bag.quantity(:NORMALIUMZ),$bag.quantity(:ALOLA_USUM_RIDE_PAGER),@tauros_breaks,
         @moves,@native_links,*position,0].join(","))
    end
  end
  Witness.prepend(AlolaMeadowNebbyReturnQA::Witness)
  Witness.prepend(AlolaRoute03HauQA::Witness)
  Witness.prepend(AlolaRoute03KukuiQA::Witness)
  Witness.prepend(AlolaHalaIkiTrialQA::Witness)
  Witness.prepend(AlolaHalaRewardSetQA::Witness)
  Witness.prepend(AlolaTaurosChargeQA::Witness)
end
