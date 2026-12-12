# frozen_string_literal: true
require_relative "alola_primary_v01_route2_center_hau_native"
require_relative "alola_primary_v01_verdant_offer"

module AlolaPrimaryV01VerdantOfferProbe
  O=BlueAlolaV01VerdantOffer
  G=AlolaPrimaryV01VerdantGalleryProbe
  A=BlueAlolaFirstHauPrimary
  H=AlolaPrimaryV01HauProbe
  N=AlolaHomeNative
  Y=AlolaPrimaryV01SchoolyardProbe
  R=BlueAlolaV01Route2CenterHau
  MARK="ALOLA_PRIMARY_V01_VERDANT_OFFER_NATIVE_OK"
  COLD="ALOLA_PRIMARY_V01_VERDANT_OFFER_REOPEN_OK"
  def self.act(wanted)
    Y.action(O::ID,8,G::P,G::P,8)
    A.need(O.outcome==wanted,"Ilima offer expected #{wanted}, got #{O.outcome.inspect}")
  end
  def self.run(phase,nonce,saves,profile)
    AlolaPrimaryV01LillieProbe.ensure_stone_catalog
    slot=File.expand_path(SaveData.get_full_path("File A"))
    A.need(File.dirname(slot).casecmp?(saves) && Dir.children(saves)==[File.basename(slot)],"Ilima save outside QA")
    bytes=File.binread(slot)
    save=SaveData.read_from_file(slot)
    A.need(SaveData.valid?(save),"Ilima predecessor invalid")
    SaveData.mark_values_as_unloaded
    Game.load(save)
    A.need(O.state && R.state["gift"] && O.verified_gallery? && !File.exist?("Data/Map6012.rxdata"),
      "Ilima must only use the authenticated gallery while Route 3 is sealed")
    AlolaIkiSeamSaveBoundary.install!
    fence=File.join(profile,phase+"-fence")
    Dir.mkdir(fence)
    $player.autosave_steps=0
    $game_system.encounter_disabled=true
    party=G.party_signature
    items=R::INV.inventory
    replies=[]
    response=false
    O.define_singleton_method(:say) { |line| replies << line }
    O.define_singleton_method(:confirm?) { response }
    if phase=="verdant_offer_v01"
      A.need(A.position==R::STAND && !O.state["started"],"Ilima must start from Hau's genuine save")
      H.scene(fence) do
        File.readlines("Data/alola-primary-v01-verdant-offer.csv",chomp:true).each do |row|
          d,x,y=row.split(",").map { |v| Integer(v) }
          N.step(d,[6011,x,y])
        end
        Y.action(25,2,G::P,G::P,2)
        act(:declined)
        A.need(!O.state["started"],"refusal counted as trial acceptance")
        Y.action(25,2,G::P,G::P,2)
        response=true
        act(:accepted)
        act(:already_started)
        Y.action(25,2,G::P,G::C,8)
        Y.action(1,2,G::C,G::C,2)
      end
      A.need(A.position==G::C && O.state["started"] && replies.count { |x| x.include?("começou") }==1 &&
        replies.last=="A prova ainda não terminou.","Ilima did not lock the trial exactly once")
      A.need(R::INV.inventory==items && G.party_signature==party && File.binread(slot)==bytes &&
        Dir.empty?(fence) && Game.save("File A",safe:true),"Ilima wrote outside the explicit QA save")
      marker=MARK
    else
      A.need(phase=="verdant_offer_v01_cold" && A.position==G::C && O.state["started"],"Ilima consent lost on reopen")
      H.scene(fence) { Y.action(1,2,G::C,G::C,2) }
      A.need(A.position==G::C && replies==["A prova ainda não terminou."] && R::INV.inventory==items &&
        G.party_signature==party && File.binread(slot)==bytes && Dir.empty?(fence),
        "reopen allowed escape or mutated state")
      marker=COLD
    end
    File.binwrite("Data/alola-home6027-#{phase}.txt",[nonce,marker,6032,1].join(","))
    puts marker
  end
end
