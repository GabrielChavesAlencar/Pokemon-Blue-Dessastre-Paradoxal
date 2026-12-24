# Only the verified, exact Team Star finale portraits. No generic fallback.
module PaldeaQAStarFinaleVerifiedPortraits
  ASSETS={
    :PALDEA_QA_STAR_PENNY=>["Graphics/Trainers/MAPID_STAR_PENNY.png","1b925b8d56a7af02f4c5a166d44d41cb3b24f8d511225dbda858f2afe2061354"],
    :PALDEA_QA_STAR_CLAVELL=>["Graphics/Trainers/PaldeaQAClavellScarletFront.png","111f148a45c7596fce99b1e83352c8b7c6790f85d5928490bc65d3406a0e32ef"]
  }.freeze
  def portrait(type,pose)
    spec=ASSETS[type]
    return super unless pose==:front && spec && BlueKalosAndroidBoot.owned? && owned_type?(type)
    if type==:PALDEA_QA_STAR_CLAVELL
      return super unless $PokemonGlobal && PaldeaKlawfNative.edition($PokemonGlobal)==:Scarlet
    end
    path,pin=spec
    PaldeaAndroidDisposableProfile.verify!(path,pin,BlueMapIDKalosStartSeal.crypto,4_000_000)
    path
  rescue StandardError
    super
  end
end
PaldeaIdentidadesProgramadas.singleton_class.prepend(PaldeaQAStarFinaleVerifiedPortraits) if BlueKalosAndroidBoot.owned?
