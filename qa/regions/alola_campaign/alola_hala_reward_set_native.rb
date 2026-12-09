# Native bag + owned session rewards. No mounting or rock traversal here.
module AlolaHalaRewardSetQA
  MARK="ALOLA_AL01BM_NATIVE_HALA_STAMP_PAGER_TAUROS_REGISTRATION_OK"
  PAGER=:ALOLA_USUM_RIDE_PAGER
  CRYSTAL=:FIGHTINIUMZ
  AT=[6000,14,9].freeze
  Victory=Struct.new(:owner,:venue)
  Stamp=Struct.new(:owner,:island)
  Ride=Struct.new(:owner,:species,:move)

  def self.need(ok,text)
    AlolaReconContactQA.need(ok,"Hala rewards: #{text}")
  end

  module Witness
    def after_iki_platform
      pager=GameData::Item.try_get(PAGER)
      AlolaHalaRewardSetQA.need(pager && pager.is_key_item? && pager.pocket==8 &&
        pager.name=="Ride Pager" && pager.price==0 && $bag.quantity(PAGER)==0,
        "native compiler did not load the scoped Ride Pager key item")
      @hala_win_proof=nil
      @hala_stamp=nil
      @hala_ride=nil
      @hala_registration_refused=0
      @hala_registration_count=0
      super
      AlolaHalaRewardSetQA.need(owned_ride?( @hala_ride ) && @hala_stamp.island==:melemele &&
        @hala_registration_count==1 && @hala_registration_refused==3 &&
        $bag.quantity(PAGER)==1 && $bag.quantity(CRYSTAL)==1 && position==AT,
        "regional awards or counters changed after victory")
      File.binwrite("Data/blue-alola-hala-rewards-pass.txt",
        [ENV.fetch("BLUE_ALOLA_ROUTE03_NONCE"),MARK,1,$bag.quantity(PAGER),1,
         $bag.quantity(CRYSTAL),@hala_registration_refused,0,0,*position].join(","))
    end

    def hala_press(actor,proof,expected)
      super
      if expected==:missing || expected==:lost
        AlolaHalaRewardSetQA.need(!award_ride(Object.new) && @hala_stamp.nil? &&
          @hala_ride.nil? && $bag.quantity(PAGER)==0 && !owned_ride?(nil),
          "the early or lost duel unlocked Ride Pager")
      end
    end

    def after_hala_crystal
      super
      actor=$game_map.events.fetch(AlolaHalaIkiTrialQA::ID)
      AlolaHalaRewardSetQA.need(position==AT && pbMapInterpreter.running? &&
        pbMapInterpreter.get_self.equal?(actor) && @hala_results==[2,1] &&
        @hala_awards==1 && @hala_win_proof.nil? && $bag.quantity(CRYSTAL)==1,
        "registration requires the owned native Hala win and crystal")
      @hala_win_proof=Victory.new(@recon_owner,6000).freeze
      AlolaHalaRewardSetQA.need(award_ride(@hala_win_proof) &&
        !award_ride(@hala_win_proof),"Ride registration did not grant exactly once")
    end

    def award_ride(proof)
      unless @hala_win_proof && @hala_win_proof.equal?(proof) &&
        proof.owner.equal?(@recon_owner) && proof.venue==6000 && @hala_stamp.nil? && @hala_ride.nil?
        @hala_registration_refused+=1
        return false
      end
      AlolaHalaRewardSetQA.need($bag.quantity(PAGER)==0 && $bag.add(PAGER,1) &&
        $bag.quantity(PAGER)==1,"native bag rejected or duplicated Ride Pager")
      @hala_stamp=Stamp.new(@recon_owner,:melemele).freeze
      @hala_ride=Ride.new(@recon_owner,:TAUROS,:charge).freeze
      @hala_registration_count+=1
      true
    end

    def owned_ride?(ticket)
      @hala_ride && @hala_ride.equal?(ticket) && ticket.owner.equal?(@recon_owner) &&
        @hala_stamp && @hala_stamp.owner.equal?(@recon_owner) && ticket.species==:TAUROS &&
        ticket.move==:charge && $bag.quantity(PAGER)==1
    end

    def iki_chain_progress_preserved?(baseline)
      return super unless @hala_registration_count==1
      copy=Marshal.load(baseline.first)
      AlolaHalaRewardSetQA.need(copy.quantity(CRYSTAL)==0 && copy.quantity(PAGER)==0 &&
         copy.add(CRYSTAL,1) && copy.add(PAGER,1),"baseline already contains awards")
      recon_progress==[Marshal.dump(copy),*baseline.drop(1)]
    end
  end
end
AlolaRoute03MeadowNative::Witness.prepend(AlolaHalaRewardSetQA::Witness)
