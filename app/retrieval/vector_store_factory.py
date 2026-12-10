from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from app.enums import VectorStoreType
from app.exceptions import VectorStoreError, ConfigurationError
from app.embeddings.embedding_factory import BaseEmbeddingService
from config import Settings
from app.logger import logger


class BaseVectorStore(ABC):
    """Abstract base class for vector stores"""
    
    def __init__(self, settings: Settings, embedding_service: BaseEmbeddingService):
        self.settings = settings
        self.embedding_service = embedding_service
        self.collection_name = settings.vector_collection_name
    
    @abstractmethod
    async def initialize(self) -> None:
        """Initialize the vector store"""
        pass
    
    @abstractmethod
    async def add_documents(
        self,
        documents: List[str],
        metadatas: List[Dict[str, Any]],
        ids: Optional[List[str]] = None
    ) -> List[str]:
        """Add documents to the vector store"""
        pass
    
    @abstractmethod
    async def search(
        self,
        query: str,
        n_results: int = 5,
        where: Optional[Dict[str, Any]] = None,
        score_threshold: Optional[float] = None
    ) -> List[Dict[str, Any]]:
        """Search for similar documents"""
        pass
    
    @abstractmethod
    async def delete_documents(self, document_ids: List[str]) -> int:
        """Delete documents by IDs"""
        pass
    
    @abstractmethod
    async def get_collection_stats(self) -> Dict[str, Any]:
        """Get collection statistics"""
        pass
    
    @abstractmethod
    async def close(self) -> None:
        """Close the vector store connection"""
        pass


class ChromaVectorStore(BaseVectorStore):
    """ChromaDB vector store implementation"""
    
    def __init__(self, settings: Settings, embedding_service: BaseEmbeddingService):
        super().__init__(settings, embedding_service)
        self.client = None
        self.collection = None
    
    async def initialize(self) -> None:
        """Initialize ChromaDB client and collection"""
        try:
            import chromadb
            from chromadb.config import Settings as ChromaSettings
            
            # Initialize ChromaDB client
            self.client = chromadb.HttpClient(
                host=self.settings.chroma_host,
                port=self.settings.chroma_port,
                settings=ChromaSettings(
                    chroma_db_impl="duckdb+parquet",
                    persist_directory=self.settings.vector_persist_directory
                )
            )
            
            # Get or create collection
            try:
                self.collection = self.client.get_collection(name=self.collection_name)
                logger.info(f"Connected to existing ChromaDB collection: {self.collection_name}")
            except Exception:
                self.collection = self.client.create_collection(
                    name=self.collection_name,
                    metadata={"description": "RAG document embeddings"}
                )
                logger.info(f"Created new ChromaDB collection: {self.collection_name}")
                
        except ImportError:
            raise VectorStoreError("ChromaDB library not installed")
        except Exception as e:
            raise VectorStoreError(f"Failed to initialize ChromaDB: {str(e)}")
    
    async def add_documents(
        self,
        documents: List[str],
        metadatas: List[Dict[str, Any]],
        ids: Optional[List[str]] = None
    ) -> List[str]:
        """Add documents to ChromaDB"""
        try:
            if not self.collection:
                raise VectorStoreError("ChromaDB collection not initialized")
            
            # Generate IDs if not provided
            if not ids:
                import uuid
                ids = [str(uuid.uuid4()) for _ in documents]
            
            # Generate embeddings
            embeddings = await self.embedding_service.embed_texts(documents)
            
            # Add to ChromaDB
            self.collection.add(
                embeddings=embeddings,
                documents=documents,
                metadatas=metadatas,
                ids=ids
            )
            
            logger.info(f"Added {len(documents)} documents to ChromaDB")
            return ids
            
        except Exception as e:
            raise VectorStoreError(f"Failed to add documents to ChromaDB: {str(e)}")
    
    async def search(
        self,
        query: str,
        n_results: int = 5,
        where: Optional[Dict[str, Any]] = None,
        score_threshold: Optional[float] = None
    ) -> List[Dict[str, Any]]:
        """Search ChromaDB for similar documents"""
        try:
            if not self.collection:
                raise VectorStoreError("ChromaDB collection not initialized")
            
            # Generate query embedding
            query_embedding = await self.embedding_service.embed_text(query)
            
            # Search in ChromaDB
            results = self.collection.query(
                query_embeddings=[query_embedding],
                n_results=n_results,
                where=where,
                include=["documents", "metadatas", "distances"]
            )
            
            # Format results
            formatted_results = []
            if results["documents"] and results["documents"][0]:
                for i in range(len(results["documents"][0])):
                    distance = results["distances"][0][i]
                    similarity_score = 1 - distance
                    
                    if score_threshold and similarity_score < score_threshold:
                        continue
                    
                    formatted_results.append({
                        "id": results["ids"][0][i],
                        "content": results["documents"][0][i],
                        "metadata": results["metadatas"][0][i] or {},
                        "score": similarity_score
                    })
            
            return formatted_results
            
        except Exception as e:
            raise VectorStoreError(f"Failed to search ChromaDB: {str(e)}")
    
    async def delete_documents(self, document_ids: List[str]) -> int:
        """Delete documents from ChromaDB"""
        try:
            if not self.collection:
                raise VectorStoreError("ChromaDB collection not initialized")
            
            self.collection.delete(ids=document_ids)
            logger.info(f"Deleted {len(document_ids)} documents from ChromaDB")
            return len(document_ids)
            
        except Exception as e:
            raise VectorStoreError(f"Failed to delete documents from ChromaDB: {str(e)}")
    
    async def get_collection_stats(self) -> Dict[str, Any]:
        """Get ChromaDB collection statistics"""
        try:
            if not self.collection:
                raise VectorStoreError("ChromaDB collection not initialized")
            
            count = self.collection.count()
            return {
                "collection_name": self.collection_name,
                "document_count": count,
                "embedding_dimension": self.embedding_service.get_dimension()
            }
            
        except Exception as e:
            raise VectorStoreError(f"Failed to get collection stats: {str(e)}")
    
    async def close(self) -> None:
        """Close ChromaDB connection"""
        try:
            if self.client:
                self.client = None
                self.collection = None
                logger.info("Closed ChromaDB connection")
        except Exception as e:
            logger.error(f"Error closing ChromaDB connection: {str(e)}")


class PineconeVectorStore(BaseVectorStore):
    """Pinecone vector store implementation"""
    
    def __init__(self, settings: Settings, embedding_service: BaseEmbeddingService):
        super().__init__(settings, embedding_service)
        self.index = None
        self.index_name = settings.pinecone_index_name
    
    async def initialize(self) -> None:
        """Initialize Pinecone"""
        try:
            import pinecone
            
            if not self.settings.pinecone_api_key:
                raise ConfigurationError("Pinecone API key is required")
            
            pinecone.init(
                api_key=self.settings.pinecone_api_key,
                environment=self.settings.pinecone_environment
            )
            
            # Check if index exists, create if not
            if self.index_name not in pinecone.list_indexes():
                pinecone.create_index(
                    name=self.index_name,
                    dimension=self.embedding_service.get_dimension(),
                    metric="cosine"
                )
                logger.info(f"Created Pinecone index: {self.index_name}")
            
            self.index = pinecone.Index(self.index_name)
            logger.info(f"Connected to Pinecone index: {self.index_name}")
            
        except ImportError:
            raise VectorStoreError("Pinecone library not installed")
        except Exception as e:
            raise VectorStoreError(f"Failed to initialize Pinecone: {str(e)}")
    
    async def add_documents(
        self,
        documents: List[str],
        metadatas: List[Dict[str, Any]],
        ids: Optional[List[str]] = None
    ) -> List[str]:
        """Add documents to Pinecone"""
        try:
            if not self.index:
                raise VectorStoreError("Pinecone index not initialized")
            
            if not ids:
                import uuid
                ids = [str(uuid.uuid4()) for _ in documents]
            
            embeddings = await self.embedding_service.embed_texts(documents)
            
            # Prepare vectors for Pinecone
            vectors = []
            for i, (doc_id, embedding, document, metadata) in enumerate(zip(ids, embeddings, documents, metadatas)):
                vector_data = {
                    "id": doc_id,
                    "values": embedding,
                    "metadata": {**metadata, "text": document}
                }
                vectors.append(vector_data)
            
            # Upsert vectors
            self.index.upsert(vectors=vectors)
            logger.info(f"Added {len(documents)} documents to Pinecone")
            return ids
            
        except Exception as e:
            raise VectorStoreError(f"Failed to add documents to Pinecone: {str(e)}")
    
    async def search(
        self,
        query: str,
        n_results: int = 5,
        where: Optional[Dict[str, Any]] = None,
        score_threshold: Optional[float] = None
    ) -> List[Dict[str, Any]]:
        """Search Pinecone for similar documents"""
        try:
            if not self.index:
                raise VectorStoreError("Pinecone index not initialized")
            
            query_embedding = await self.embedding_service.embed_text(query)
            
            # Query Pinecone
            response = self.index.query(
                vector=query_embedding,
                top_k=n_results,
                filter=where,
                include_metadata=True
            )
            
            # Format results
            formatted_results = []
            for match in response.matches:
                if score_threshold and match.score < score_threshold:
                    continue
                
                formatted_results.append({
                    "id": match.id,
                    "content": match.metadata.get("text", ""),
                    "metadata": {k: v for k, v in match.metadata.items() if k != "text"},
                    "score": match.score
                })
            
            return formatted_results
            
        except Exception as e:
            raise VectorStoreError(f"Failed to search Pinecone: {str(e)}")
    
    async def delete_documents(self, document_ids: List[str]) -> int:
        """Delete documents from Pinecone"""
        try:
            if not self.index:
                raise VectorStoreError("Pinecone index not initialized")
            
            self.index.delete(ids=document_ids)
            logger.info(f"Deleted {len(document_ids)} documents from Pinecone")
            return len(document_ids)
            
        except Exception as e:
            raise VectorStoreError(f"Failed to delete documents from Pinecone: {str(e)}")
    
    async def get_collection_stats(self) -> Dict[str, Any]:
        """Get Pinecone index statistics"""
        try:
            if not self.index:
                raise VectorStoreError("Pinecone index not initialized")
            
            stats = self.index.describe_index_stats()
            return {
                "index_name": self.index_name,
                "document_count": stats.total_vector_count,
                "embedding_dimension": stats.dimension
            }
            
        except Exception as e:
            raise VectorStoreError(f"Failed to get Pinecone stats: {str(e)}")
    
    async def close(self) -> None:
        """Close Pinecone connection"""
        self.index = None
        logger.info("Closed Pinecone connection")


class WeaviateVectorStore(BaseVectorStore):
    """Weaviate vector store implementation"""
    
    def __init__(self, settings: Settings, embedding_service: BaseEmbeddingService):
        super().__init__(settings, embedding_service)
        self.client = None
        self.class_name = settings.weaviate_class_name
    
    async def initialize(self) -> None:
        """Initialize Weaviate"""
        try:
            import weaviate
            
            if not self.settings.weaviate_url:
                raise ConfigurationError("Weaviate URL is required")
            
            auth_config = None
            if self.settings.weaviate_api_key:
                auth_config = weaviate.AuthApiKey(api_key=self.settings.weaviate_api_key)
            
            self.client = weaviate.Client(
                url=self.settings.weaviate_url,
                auth_client_secret=auth_config
            )
            
            # Create class if not exists
            if not self.client.schema.exists(self.class_name):
                class_schema = {
                    "class": self.class_name,
                    "description": "RAG document embeddings",
                    "properties": [
                        {
                            "name": "text",
                            "dataType": ["text"],
                            "description": "Document content"
                        },
                        {
                            "name": "metadata",
                            "dataType": ["text"],
                            "description": "Document metadata"
                        }
                    ]
                }
                self.client.schema.create_class(class_schema)
                logger.info(f"Created Weaviate class: {self.class_name}")
            else:
                logger.info(f"Connected to existing Weaviate class: {self.class_name}")
                
        except ImportError:
            raise VectorStoreError("Weaviate library not installed")
        except Exception as e:
            raise VectorStoreError(f"Failed to initialize Weaviate: {str(e)}")
    
    async def add_documents(
        self,
        documents: List[str],
        metadatas: List[Dict[str, Any]],
        ids: Optional[List[str]] = None
    ) -> List[str]:
        """Add documents to Weaviate"""
        try:
            if not self.client:
                raise VectorStoreError("Weaviate client not initialized")
            
            if not ids:
                import uuid
                ids = [str(uuid.uuid4()) for _ in documents]
            
            embeddings = await self.embedding_service.embed_texts(documents)
            
            # Add documents with embeddings
            with self.client.batch() as batch:
                for doc_id, document, metadata, embedding in zip(ids, documents, metadatas, embeddings):
                    data_object = {
                        "text": document,
                        "metadata": str(metadata)  # Weaviate stores as string
                    }
                    
                    batch.add_data_object(
                        data_object=data_object,
                        class_name=self.class_name,
                        uuid=doc_id,
                        vector=embedding
                    )
            
            logger.info(f"Added {len(documents)} documents to Weaviate")
            return ids
            
        except Exception as e:
            raise VectorStoreError(f"Failed to add documents to Weaviate: {str(e)}")
    
    async def search(
        self,
        query: str,
        n_results: int = 5,
        where: Optional[Dict[str, Any]] = None,
        score_threshold: Optional[float] = None
    ) -> List[Dict[str, Any]]:
        """Search Weaviate for similar documents"""
        try:
            if not self.client:
                raise VectorStoreError("Weaviate client not initialized")
            
            query_embedding = await self.embedding_service.embed_text(query)
            
            # Build query
            query_builder = (
                self.client.query
                .get(self.class_name, ["text", "metadata"])
                .with_near_vector({"vector": query_embedding})
                .with_limit(n_results)
                .with_additional(["certainty", "id"])
            )
            
            if where:
                # Add where filter if provided
                query_builder = query_builder.with_where(where)
            
            response = query_builder.do()
            
            # Format results
            formatted_results = []
            if "data" in response and "Get" in response["data"]:
                documents = response["data"]["Get"][self.class_name]
                for doc in documents:
                    certainty = doc["_additional"]["certainty"]
                    
                    if score_threshold and certainty < score_threshold:
                        continue
                    
                    try:
                        import json
                        metadata = json.loads(doc["metadata"])
                    except:
                        metadata = {}
                    
                    formatted_results.append({
                        "id": doc["_additional"]["id"],
                        "content": doc["text"],
                        "metadata": metadata,
                        "score": certainty
                    })
            
            return formatted_results
            
        except Exception as e:
            raise VectorStoreError(f"Failed to search Weaviate: {str(e)}")
    
    async def delete_documents(self, document_ids: List[str]) -> int:
        """Delete documents from Weaviate"""
        try:
            if not self.client:
                raise VectorStoreError("Weaviate client not initialized")
            
            deleted_count = 0
            for doc_id in document_ids:
                try:
                    self.client.data_object.delete(uuid=doc_id, class_name=self.class_name)
                    deleted_count += 1
                except Exception:
                    continue
            
            logger.info(f"Deleted {deleted_count} documents from Weaviate")
            return deleted_count
            
        except Exception as e:
            raise VectorStoreError(f"Failed to delete documents from Weaviate: {str(e)}")
    
    async def get_collection_stats(self) -> Dict[str, Any]:
        """Get Weaviate collection statistics"""
        try:
            if not self.client:
                raise VectorStoreError("Weaviate client not initialized")
            
            # Get aggregate count
            response = (
                self.client.query
                .aggregate(self.class_name)
                .with_meta_count()
                .do()
            )
            
            count = 0
            if "data" in response and "Aggregate" in response["data"]:
                aggregate_data = response["data"]["Aggregate"][self.class_name]
                if aggregate_data and len(aggregate_data) > 0:
                    count = aggregate_data[0]["meta"]["count"]
            
            return {
                "class_name": self.class_name,
                "document_count": count,
                "embedding_dimension": self.embedding_service.get_dimension()
            }
            
        except Exception as e:
            raise VectorStoreError(f"Failed to get Weaviate stats: {str(e)}")
    
    async def close(self) -> None:
        """Close Weaviate connection"""
        self.client = None
        logger.info("Closed Weaviate connection")


class VectorStoreFactory:
    """Factory for creating vector stores"""
    
    _stores = {
        VectorStoreType.CHROMADB: ChromaVectorStore,
        VectorStoreType.PINECONE: PineconeVectorStore,
        VectorStoreType.WEAVIATE: WeaviateVectorStore,
    }
    
    @classmethod
    def create_vector_store(
        cls,
        store_type: str,
        settings: Settings,
        embedding_service: BaseEmbeddingService
    ) -> BaseVectorStore:
        """Create a vector store based on type"""
        try:
            store_enum = VectorStoreType(store_type)
        except ValueError:
            raise ConfigurationError(f"Unsupported vector store type: {store_type}")
        
        store_class = cls._stores.get(store_enum)
        if not store_class:
            raise ConfigurationError(f"Vector store not found for type: {store_type}")
        
        return store_class(settings, embedding_service)
    
    @classmethod
    def register_store(cls, store_type: VectorStoreType, store_class: type):
        """Register a custom vector store"""
        cls._stores[store_type] = store_class
    
    @classmethod
    def list_stores(cls) -> List[str]:
        """List available vector store types"""
        return [store.value for store in cls._stores.keys()]
